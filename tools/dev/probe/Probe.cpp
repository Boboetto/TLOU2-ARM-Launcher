#include "Module.hpp"
#include <atomic>
#include <cstdio>
#include <cstring>
#include <sys/mman.h>
#include <sys/syscall.h>
#include <unistd.h>
// Checks the game's allocator: one user per cursor, no memory handed out twice.
void F_16d3cc0_real(rx::GuestContext*);
void F_16c4f70_real(rx::GuestContext*);
namespace {
constexpr std::uint64_t Base = 0x1600000000, End = 0x1612000000, RingAt = 0x5500000000, RingN = 1u << 18;
struct Entry { std::uint64_t time, ptr; std::uint32_t size, tid; std::uint64_t heap; std::int32_t stack_index, tls_index; std::uint64_t ret[4]; std::uint64_t kind; };
static_assert(sizeof(Entry) == 80);
struct Ring { std::atomic<std::uint64_t> next; std::uint64_t pad[7]; Entry e[RingN]; };
Ring* ring() { static Ring* r = [] { void* p = mmap((void*)RingAt, sizeof(Ring), PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_NORESERVE | MAP_FIXED_NOREPLACE, -1, 0);
    fprintf(stderr, "[probe] ring at %p\n", p); return p == MAP_FAILED ? nullptr : (Ring*)p; }(); return r; }
std::atomic<std::uint64_t> used[(End - Base) / 16 / 64];
std::atomic<int> reports{0};
std::uint32_t tid() { static thread_local std::uint32_t t = syscall(SYS_gettid); return t; }
[[gnu::noinline]] std::uint32_t tid_now() { asm volatile(""); return tid(); }
std::uint64_t now() { std::uint64_t v; asm volatile("mrs %0, cntvct_el0" : "=r"(v)); return v; }
template <class T> T L(std::uint64_t a) { return __atomic_load_n((const T*)a, __ATOMIC_ACQUIRE); }
void frames(rx::GuestContext* c, std::uint64_t* out) {
    out[0] = L<std::uint64_t>(c->gpr[4]); std::uint64_t bp = c->gpr[5], sp = c->gpr[4];
    for (int i = 1; i < 4; ++i) { if (bp < sp || bp > sp + 0x100000 || (bp & 7)) { out[i] = 0; continue; } out[i] = L<std::uint64_t>(bp + 8); bp = L<std::uint64_t>(bp); }
}
int tls_index(rx::GuestContext* c) {
    const std::uint64_t v = L<std::uint64_t>(L<std::uint64_t>(c->fsBase) + L<std::uint64_t>(rx_module_base + 0x2fa44c0));
    return (v & 0x8000) ? int(v ^ 0x8000) : -1;
}
void print(const char* what, const Entry& e) {
    fprintf(stderr, "[probe] %s: t %llu tid %u kind %llu heap %llx ptr %llx size %x index stack %d tls %d from %llx %llx %llx %llx\n", what, (unsigned long long)e.time, e.tid, (unsigned long long)e.kind,
            (unsigned long long)e.heap, (unsigned long long)e.ptr, e.size, e.stack_index, e.tls_index, (unsigned long long)(e.ret[0] - rx_module_base), (unsigned long long)(e.ret[1] - rx_module_base),
            (unsigned long long)(e.ret[2] - rx_module_base), (unsigned long long)(e.ret[3] - rx_module_base));
}
void history(std::uint64_t ptr, std::uint64_t size) {
    Ring* r = ring(); if (!r) return; const std::uint64_t n = r->next.load(); int found = 0;
    for (std::uint64_t i = n; i-- > (n > RingN ? n - RingN : 0) && found < 12;) { const Entry& e = r->e[i % RingN];
        if ((e.kind == 0 && e.ptr < ptr + size && e.ptr + e.size > ptr) || (e.kind == 1 && (e.ptr >> 21) == (ptr >> 21))) { print("  earlier", e); ++found; } }
}
void put(const Entry& e) { if (Ring* r = ring()) r->e[r->next.fetch_add(1) % RingN] = e; }
} // namespace
void F_16d3cc0(rx::GuestContext* c) {
    Entry e{}; e.heap = c->gpr[7]; e.size = std::uint32_t(c->gpr[6]); if (e.size == 0) e.size = 1; frames(c, e.ret);
    e.tls_index = tls_index(c); e.stack_index = -2;
    const std::uint64_t sys = L<std::uint64_t>(rx_module_base + 0x3699900), sp = c->gpr[4] - 0x50;
    if (sys && (sp & 0xffffffffc0000000ull) == L<std::uint64_t>(sys + 0x60)) { const std::uint64_t b = sp & ~0xfffffull; e.stack_index = L<std::uint64_t>(b + 0x20) ? int(L<std::uint64_t>(b + 0x28)) : e.tls_index; }
    if (e.stack_index != -2 && e.stack_index != e.tls_index && reports.fetch_add(1) < 40) print("INDEX MISMATCH", e);
    std::uint64_t busy = 0; const bool own = e.stack_index >= 0 && e.stack_index <= 6 && !(L<std::uint32_t>(e.heap + 0x4f8) & 1);
    if (own) { busy = e.heap + e.stack_index * 0x80 + 0x80 + 0x30; const std::uint64_t old = __atomic_exchange_n((std::uint64_t*)busy, std::uint64_t(tid_now()), __ATOMIC_SEQ_CST);
        if (old != 0 && reports.fetch_add(1) < 40) { print("CURSOR SHARED", e); fprintf(stderr, "[probe]   with thread %llu\n", (unsigned long long)old); } }
    F_16d3cc0_real(c);
    if (own) __atomic_store_n((std::uint64_t*)busy, 0, __ATOMIC_SEQ_CST);
    e.ptr = c->gpr[0]; e.time = now(); e.tid = tid_now(); put(e);
    if (e.ptr >= Base && e.ptr + e.size <= End) { bool twice = false; std::uint64_t a = (e.ptr - Base + 15) / 16, z = (e.ptr - Base + e.size) / 16;
        while (a < z) { const std::uint64_t w = a / 64, bit = a % 64, n = std::min<std::uint64_t>(64 - bit, z - a); const std::uint64_t m = (n == 64 ? ~0ull : ((1ull << n) - 1)) << bit; if (used[w].fetch_or(m) & m) twice = true; a += n; }
        if (twice && reports.fetch_add(1) < 40) { print("MEMORY GIVEN TWICE", e); history(e.ptr, e.size); } }
}
void F_16c4f70(rx::GuestContext* c) {
    Entry e{}; e.kind = 1; e.heap = c->gpr[7]; e.size = std::uint32_t(c->gpr[6]); frames(c, e.ret); e.ret[3] = c->gpr[2] + rx_module_base; e.tls_index = tls_index(c);
    F_16c4f70_real(c);
    e.ptr = c->gpr[0]; e.time = now(); e.tid = tid_now(); put(e);
    if (e.ptr >= Base && e.ptr + e.size <= End) { const std::uint64_t size = (e.size + 0x1fffffull) & ~0x1fffffull; for (std::uint64_t w = (e.ptr - Base) / 1024; w < (e.ptr - Base + size) / 1024 && w < sizeof(used) / 8; ++w) used[w].store(0); }
}
