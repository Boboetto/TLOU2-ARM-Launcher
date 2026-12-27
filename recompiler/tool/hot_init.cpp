// Entry of librx_hot.so: better compiled copies of the game functions that cost the most time.
// They take the place of the copies in librx_tlou2.so (their entry becomes a jump), only in memory.
#include "rx/Vector.hpp"

#include <cstdio>
#include <cstdlib>
#include <sched.h>
#include <sys/mman.h>
#include <time.h>

extern const unsigned rx_hot_count;
extern const rx::FunctionEntry rx_hot_functions[];
extern const unsigned rx_outside_count;
extern const std::uint32_t rx_outside_address[];
extern const unsigned rx_all_count;
extern const std::uint32_t rx_all_functions[];
void rx_set_outside(unsigned index, rx::GuestFunction function);

extern "C" {
#if defined(RX_FIXED_BASE)
RX_LOCAL rx::GuestFunction rx_direct_table[rx::DirectTableEntries];
#else
RX_LOCAL std::uint64_t rx_module_base = 0;
RX_LOCAL rx::GuestFunction* rx_direct_table = nullptr;
#endif
RX_LOCAL std::uint32_t rx_scene_width = 1920, rx_scene_height = 1080, rx_fog_height = 900;

// The size of the scene; the fog code knows 900, 1080, 1440 and 2160 lines: another height takes the place of 900.
__attribute__((visibility("default"))) void rx_hot_scene(std::uint32_t width, std::uint32_t height) {
    rx_scene_width = width;
    rx_scene_height = height;
    rx_fog_height = height == 1080 || height == 1440 || height == 2160 ? 900 : height;
}

// Same result as the search in the sorted list, in one memory access.
RX_LOCAL rx::GuestFunction rx_lookup(std::uint64_t address) {
    const std::uint64_t offset = address - rx_module_base;
    return offset < rx::DirectTableEntries << 4 && (offset & 15) == 0 ? rx_direct_table[offset >> 4] : nullptr;
}

// For a library that holds the whole game: sets it up and returns its lookup function (nullptr: only a part).
__attribute__((visibility("default"))) rx::GuestFunction (*rx_game_init(std::uint64_t base))(std::uint64_t) {
    using namespace rx;
    if (rx_outside_count != 0 || rx_hot_count != rx_all_count) return nullptr;
#if defined(RX_FIXED_BASE)
    if (base != rx_module_base) return nullptr;
#else
    void* table = mmap(nullptr, DirectTableEntries * sizeof(GuestFunction), PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_NORESERVE, -1, 0);
    if (table == MAP_FAILED) return nullptr;
    rx_module_base = base;
    rx_direct_table = static_cast<GuestFunction*>(table);
#endif
    for (unsigned index = 0; index < rx_hot_count; ++index) rx_direct_table[rx_hot_functions[index].address >> 4] = rx_hot_functions[index].function;
    return &rx_lookup;
}

#if !defined(RX_FIXED_BASE)
// redirect(from, to): makes the function `from` a jump to `to`. Returns the number of functions in use.
__attribute__((visibility("default"))) long rx_hot_init(std::uint64_t base, rx::GuestFunction (*lookup)(std::uint64_t),
                                                        bool (*redirect)(void* from, void* to), bool (*skipped)(std::uint64_t elf)) {
    using namespace rx;
    void* table = mmap(nullptr, DirectTableEntries * sizeof(GuestFunction), PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_NORESERVE, -1, 0);
    if (table == MAP_FAILED) return -1;
    rx_module_base = base;
    rx_direct_table = static_cast<GuestFunction*>(table);
    for (unsigned index = 0; index < rx_all_count; ++index) {
        const std::uint64_t address = rx_all_functions[index];
        if ((address & 15) == 0 && address >> 4 < DirectTableEntries) rx_direct_table[address >> 4] = lookup(base + address);
    }
    long used = 0;
    for (unsigned index = 0; index < rx_hot_count; ++index) {
        const auto& entry = rx_hot_functions[index];
        GuestFunction old = rx_direct_table[entry.address >> 4];
        if (old == nullptr) return -2;
        if (skipped(entry.address)) {
            redirect(reinterpret_cast<void*>(entry.function), reinterpret_cast<void*>(old));
            continue;
        }
        if (!redirect(reinterpret_cast<void*>(old), reinterpret_cast<void*>(entry.function))) return -3;
        rx_direct_table[entry.address >> 4] = entry.function;
        ++used;
    }
    for (unsigned index = 0; index < rx_outside_count; ++index) {
        GuestFunction function = rx_lookup(base + rx_outside_address[index]);
        if (function == nullptr) return -4;
        rx_set_outside(index, function);
    }
    redirect(reinterpret_cast<void*>(lookup), reinterpret_cast<void*>(&rx_lookup));
    return used;
}
#endif
}

// A turn of a loop that waits for the word at `address` to change (a spin lock of the game). The first
// turn only remembers the word: the loop looks at it once more. After that the core rests until somebody
// writes to its cache line, or for 100 us at most: the kernel sends an event that often. Then it sleeps: there
// are more busy threads than cores, and the one that holds the lock may be waiting for this core.
static const int rx_usual_sleep_us = 50;
extern "C" __attribute__((visibility("default"))) const int* volatile rx_pause_sleep_us = &rx_usual_sleep_us;
// How idle workers of the job system are woken and how long they poll (see idle_patch.py).
static const int rx_usual_idle_mode = 3, rx_usual_idle_poll_us = 40;
extern "C" __attribute__((visibility("default"))) const int* volatile rx_idle_mode = &rx_usual_idle_mode;
extern "C" __attribute__((visibility("default"))) const int* volatile rx_idle_poll_us = &rx_usual_idle_poll_us;
extern "C" RX_LOCAL __attribute__((noinline)) void rx_pause_on(std::uint64_t address, unsigned size) {
    static thread_local struct { std::uint64_t address, value; unsigned rests; } last;
    if ((address & (size - 1)) != 0) {
        asm volatile("isb" ::: "memory");
        return;
    }
    if (last.address != address) {
        last = {address, ~0ull, 0};
    }
    std::uint64_t value = 0;
    // sevl and the first wfe take back an event that is left over, which would end the rest at once.
#define RX_REST(load, reg)                                                                                                                  \
    asm volatile("sevl\nwfe\n" load " %" reg "0, [%1]\ncmp %x0, %2\nb.ne 1f\nwfe\n1:\n" : "=&r"(value) : "r"(address), "r"(last.value) : "cc", "memory")
    switch (size) {
    case 1: RX_REST("ldaxrb", "w"); break;
    case 2: RX_REST("ldaxrh", "w"); break;
    case 4: RX_REST("ldaxr", "w"); break;
    default: RX_REST("ldaxr", "x"); break;
    }
#undef RX_REST
    if (value != last.value) {
        last.value = value;
        last.rests = 0;
    } else if (++last.rests > 2) {
        const int sleep_us = *rx_pause_sleep_us;
        if (sleep_us > 0) {
            const timespec time{0, sleep_us * 1000L};
            nanosleep(&time, nullptr);
        } else {
            sched_yield();
        }
    }
}
