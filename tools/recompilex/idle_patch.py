#!/usr/bin/env python3
"""Recipe patch: idle workers of the Naughty Dog job system sleep until there is a job for them.

F_16e4620 is the worker. When its queues are empty the PS4 code polls them without a pause; on a phone
chip that burns power and heat. Here an idle worker polls for a moment (a job often follows at once), then
sleeps on a futex. Jobs are added under the job lock, so the function that unlocks a mutex (F_f20) wakes
the sleeping workers that have work, no more than there are jobs. A sleep ends after 1 ms in any case.

usage: idle_patch.py <Part*.cpp ...>   (the files that hold F_16e4620 and F_f20)"""
import re
import sys

HELPER = r"""
#include <atomic>
#include <cerrno>
#include <linux/futex.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>
#ifndef RX_IDLE_WORKERS
#define RX_IDLE_WORKERS
struct RxIdleWorkers {
    std::atomic<std::uint32_t> sleeping{0};
    struct alignas(64) Word { std::atomic<std::uint32_t> value{0}; } word[32];
};
inline RxIdleWorkers rx_idle_workers;
inline std::uint64_t rx_idle_system() { return rx::Load<std::uint64_t>(rx_module_base + 0x3699900); }
// What the worker's own loop tests: a job in one of the 8 queues for this worker, or one sent to it.
[[gnu::always_inline]] inline bool rx_idle_ready(std::uint64_t system, unsigned worker) {
    if (rx::Load<std::uint64_t>(system + worker * 128 + 0xa80) != 0 || rx::Load<std::uint8_t>(system + 0x58) != 0) return true;
    const std::uint64_t queues = rx::Load<std::uint64_t>(system + 0x9880) + 8 * worker;
    std::uint64_t any = 0;
    for (unsigned queue = 0; queue < 8; ++queue)
        any |= rx::Load<std::uint64_t>(queues + queue * 0x2100 + 8) | rx::Load<std::uint64_t>(queues + queue * 0x2100 + 0x2048);
    return any != 0;
}
inline std::uint64_t rx_idle_ticks() { std::uint64_t v; asm volatile("isb; mrs %0, cntvct_el0" : "=r"(v)); return v; }
inline std::uint64_t rx_idle_frequency() { std::uint64_t v; asm volatile("mrs %0, cntfrq_el0" : "=r"(v)); return v; }
[[gnu::noinline]] inline void rx_idle_wait(std::uint64_t worker) {
    static const std::uint64_t poll = rx_idle_frequency() / 1000000 * 40; // 40 us
    static thread_local bool slept = false;                              // the last sleep brought no job
    const std::uint64_t system = rx_idle_system();
    if (worker >= 32) { asm volatile("yield"); return; }
    if (!slept) {
        for (const std::uint64_t start = rx_idle_ticks(); rx_idle_ticks() - start < poll;) {
            for (int i = 0; i < 16; ++i) asm volatile("isb" ::: "memory");
            if (rx_idle_ready(system, worker)) return;
        }
    }
    auto& word = rx_idle_workers.word[worker].value;
    const std::uint32_t seen = word.load(std::memory_order_acquire);
    rx_idle_workers.sleeping.fetch_or(1u << worker, std::memory_order_seq_cst);
    std::atomic_thread_fence(std::memory_order_seq_cst);
    if (!rx_idle_ready(system, worker)) {
        const timespec limit{0, 1000000};
        syscall(SYS_futex, &word, FUTEX_WAIT_PRIVATE, seen, &limit, nullptr, 0);
    }
    rx_idle_workers.sleeping.fetch_and(~(1u << worker), std::memory_order_relaxed);
    std::atomic_thread_fence(std::memory_order_acquire);
    slept = !rx_idle_ready(system, worker);
}
[[gnu::noinline]] inline void rx_idle_wake_slow(std::uint64_t system) {
    const std::uint64_t queues = rx::Load<std::uint64_t>(system + 0x9880);
    std::uint64_t jobs = 0;
    for (unsigned queue = 0; queue < 8; ++queue)
        jobs += rx::Load<std::uint64_t>(queues + queue * 0x2100) + rx::Load<std::uint64_t>(queues + queue * 0x2100 + 0x2040);
    for (std::uint32_t mask = rx_idle_workers.sleeping.load(std::memory_order_relaxed); mask != 0 && jobs != 0; mask &= mask - 1) {
        const unsigned worker = __builtin_ctz(mask);
        if (!rx_idle_ready(system, worker)) continue;
        if ((rx_idle_workers.sleeping.fetch_and(~(1u << worker), std::memory_order_acq_rel) & (1u << worker)) == 0) continue;
        auto& word = rx_idle_workers.word[worker].value;
        word.fetch_add(1, std::memory_order_release);
        syscall(SYS_futex, &word, FUTEX_WAKE_PRIVATE, 1, nullptr, nullptr, 0);
        --jobs;
    }
}
// Called when a mutex is unlocked, before it is free.
[[gnu::always_inline]] inline void rx_idle_wake(std::uint64_t mutex) {
    const std::uint64_t system = rx_idle_system();
    if (mutex != system + 0x9900 || system == 0) return;
    std::atomic_thread_fence(std::memory_order_seq_cst);
    if (rx_idle_workers.sleeping.load(std::memory_order_relaxed) != 0) rx_idle_wake_slow(system);
}
#endif
"""

done = set()
for path in sys.argv[1:]:
    src = open(path).read()
    if "RX_IDLE_WORKERS" in src:
        sys.exit(f"{path}: already patched")
    before = src
    worker = re.search(r"^void F_16e4620\(rx::GuestContext\* ctx\) \{$", src, re.M)
    if worker:
        for label, call in (("L_16e471c:;", "rx_idle_wait(r14);"), ("L_16e67a3:;", "rx_idle_wait(r14);"),
                            ("L_16e4c30:;", 'asm volatile("yield");')):
            pos = src.index(label, worker.start())
            src = src[:pos] + label + "\n    " + call + src[pos + len(label):]
        done.add("worker")
    unlock = re.search(r"^void F_f20\(rx::GuestContext\* ctx\) \{$", src, re.M)
    if unlock:
        src = src[:unlock.end()] + "\n    rx_idle_wake(ctx->gpr[7]);" + src[unlock.end():]
        done.add("unlock")
    if src != before:
        first = src.index("namespace rx_guest {")
        open(path, "w").write(src[:first] + HELPER + "\n" + src[first:])
assert done == {"worker", "unlock"}, done
print("idle workers patched")
