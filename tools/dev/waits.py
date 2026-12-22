# waits.py <Part.cpp with F_16c9900>: measures how long each caller of WaitForCounter waits (test build only)
import sys,re
p=sys.argv[1]; s=open(p).read(); a="void F_16c9900(rx::GuestContext* ctx) {"
assert s.count(a)==1
i=s.index(a)
s=s[:i]+'''static void F_16c9900_body(rx::GuestContext* ctx);
namespace {
struct RxWait { std::atomic<std::uint64_t> caller{0}, ns{0}, calls{0}, longest{0}; };
RxWait rx_waits[1024];
std::atomic<std::uint64_t> rx_waits_print{0};
std::uint64_t rx_now() { timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec * 1000000000ull + t.tv_nsec; }
struct RxEvent { std::uint64_t begin, end, caller; };
RxEvent rx_ring[4096]; std::atomic<unsigned> rx_ring_at{0};
void rx_note_wait(std::uint64_t caller, std::uint64_t begin) {
    const std::uint64_t now = rx_now(), ns = now - begin;
    if (ns > 300000) rx_ring[rx_ring_at++ & 4095] = {begin, now, caller};
    for (unsigned i = caller * 0x9e3779b97f4a7c15ull >> 54, n = 0; n < 1024; ++n, i = (i + 1) & 1023) {
        std::uint64_t old = rx_waits[i].caller.load();
        if (old == 0 && rx_waits[i].caller.compare_exchange_strong(old, caller)) old = caller;
        if (old != caller) continue;
        rx_waits[i].ns += ns; ++rx_waits[i].calls;
        if (ns > rx_waits[i].longest) rx_waits[i].longest = ns;
        break;
    }
    std::uint64_t next = rx_waits_print.load();
    if (now < next || !rx_waits_print.compare_exchange_strong(next, now + 5000000000ull)) return;
    std::pair<std::uint64_t, unsigned> top[1024]; unsigned n = 0;
    for (unsigned i = 0; i < 1024; ++i) if (rx_waits[i].ns) top[n++] = {rx_waits[i].ns.load(), i};
    std::sort(top, top + n, [](auto& a, auto& b) { return a.first > b.first; });
    char line[4096]; int at = std::snprintf(line, sizeof(line), "[waits] ms in 5 s:");
    for (unsigned k = 0; k < n && k < 24; ++k) {
        auto& w = rx_waits[top[k].second];
        at += std::snprintf(line + at, sizeof(line) - at, " %llx=%.0f/%llu(%.0f)", (unsigned long long)w.caller.load(), w.ns / 1e6, (unsigned long long)w.calls.load(), w.longest / 1e6);
    }
    std::fprintf(stderr, "%s\\n", line);
    static int dumps = 0; ++dumps;
    if (dumps >= 13 && dumps <= 15) for (unsigned k = rx_ring_at.load() - 400, n = k + 400; k != n; ++k) {
        const RxEvent e = rx_ring[k & 4095];
        if (e.end + 200000000ull > now) std::fprintf(stderr, "[wt%d] %.2f + %.2f %llx\\n", dumps, (double(e.begin) - double(now - 200000000ull)) / 1e6 , (e.end - e.begin) / 1e6, (unsigned long long)e.caller);
    }
    for (auto& w : rx_waits) { w.ns = 0; w.calls = 0; w.longest = 0; }
}
}
void F_16c9900(rx::GuestContext* ctx) {
    std::uint64_t caller = *reinterpret_cast<std::uint64_t*>(ctx->gpr[4]) - rx_module_base;
    if (caller == 0x16c9851 || caller == 0x16ca692) caller = *reinterpret_cast<std::uint64_t*>(ctx->gpr[5] + 8) - rx_module_base;
    const std::uint64_t begin = rx_now();
    F_16c9900_body(ctx);
    rx_note_wait(caller, begin);
}
static '''+s[i:].replace(a,"void F_16c9900_body(rx::GuestContext* ctx) {",1)
s='#include <atomic>\n#include <cstdio>\n#include <cstdint>\n#include <time.h>\n#include <algorithm>\n#include <utility>\n'+s
open(p,'w').write(s)
