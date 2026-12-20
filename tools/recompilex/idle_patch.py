#!/usr/bin/env python3
# Recipe patch: adaptive back-off in the Naughty Dog job-worker idle loop (F_16e4620).
# When all 8 job queues are empty the worker jumps to L_16e4c30 and rescans at once;
# on the PS4 that busy-poll is cheap, on a phone SoC it burns power and heat.
import sys, re
path = sys.argv[1]
src = open(path).read()
if "rx_idle_wait" in src:
    print("already patched"); sys.exit(0)
helper = r"""
namespace {
inline std::uint64_t rx_idle_ticks() { std::uint64_t v; asm volatile("mrs %0, cntvct_el0" : "=r"(v)); return v; }
inline std::uint64_t rx_idle_freq() { std::uint64_t v; asm volatile("mrs %0, cntfrq_el0" : "=r"(v)); return v; }
thread_local unsigned rx_idle_spins;
thread_local std::uint64_t rx_idle_last;
// Called each time a worker finds every job queue empty.
[[gnu::noinline]] void rx_idle_wait() {
    static const std::uint64_t busy_gap = rx_idle_freq() / 20000; // 50 us
    const std::uint64_t now = rx_idle_ticks();
    if (now - rx_idle_last > busy_gap) rx_idle_spins = 0; // it ran jobs since the last call
    const unsigned n = ++rx_idle_spins;
    if (n < 64) {
        asm volatile("yield");
    } else if (n < 512) {
        sched_yield();
    } else {
        const timespec ts{0, 50000};
        nanosleep(&ts, nullptr);
    }
    rx_idle_last = rx_idle_ticks();
}
}
"""
m = re.search(r"^void F_16e4620\(", src, re.M)
assert m, "F_16e4620 not found"
fn_start = m.start()
for label in ("L_16e471c:;", "L_16e4c30:;", "L_16e67a3:;"):  # spin loops: empty-queue paths
    pos = src.index(label, fn_start)
    src = src[:pos] + label + "\n    rx_idle_wait();" + src[pos+len(label):]
# helper goes before the first function definition of the file
first = re.search(r"^void F_[0-9a-f]+\(", src, re.M).start()
src = src[:first] + helper + "\n" + src[first:]
src = "#include <sched.h>\n#include <time.h>\n" + src
open(path, "w").write(src)
print("patched", path)
