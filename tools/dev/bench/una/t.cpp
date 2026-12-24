// every ordered access the compiler may use, at all offsets of a 16 byte boundary: right values, and what changes
#include "../../../TLOU2-ARM-Launcher/cpu/plain_access.h"
#include <csignal>
#include <cstdio>
#include <cstring>
#include <cstdlib>
#include <sys/mman.h>
#include <ucontext.h>
static unsigned faults, others;
static void on(int, siginfo_t* i, void* u) {
    auto& m = static_cast<ucontext_t*>(u)->uc_mcontext; auto* c = reinterpret_cast<uint32_t*>(m.pc); const uint32_t p = PlainAccess(*c);
    if (!p || i->si_code != BUS_ADRALN) { ++others; if (others > 5) _Exit(3); m.pc += 4; return; }
    ++faults; void* page = reinterpret_cast<void*>(m.pc & ~4095ull); if (mprotect(page, 4096, 7)) { puts("mprotect"); _Exit(2); }
    *c = p; __builtin___clear_cache((char*)c, (char*)(c + 1)); mprotect(page, 4096, 5);
}
#define L(n, op, w) __attribute__((noinline)) uint64_t n(const void* a) { uint64_t v = 0; asm volatile(".arch armv8.5-a\n" op : "=r"(v) : "r"(a)); return v; }
L(l2, "ldaprh %w0, [%1]", 2) L(l4, "ldapr %w0, [%1]", 4) L(l8, "ldapr %x0, [%1]", 8) L(u2, "ldapurh %w0, [%1, #-7]", 2) L(u4, "ldapur %w0, [%1, #9]", 4) L(u8, "ldapur %x0, [%1, #-17]", 8)
L(s4, "ldapursw %x0, [%1, #3]", 4) L(s2, "ldapursh %w0, [%1, #1]", 2) L(a8, "ldar %x0, [%1]", 8) L(a4, "ldar %w0, [%1]", 4)
#define ST(n, op) __attribute__((noinline)) void n(void* a, uint64_t v) { asm volatile(".arch armv8.5-a\n" op : : "r"(v), "r"(a) : "memory"); }
ST(w2, "stlrh %w0, [%1]") ST(w4, "stlr %w0, [%1]") ST(w8, "stlr %x0, [%1]") ST(v2, "stlurh %w0, [%1, #5]") ST(v4, "stlur %w0, [%1, #-3]") ST(v8, "stlur %x0, [%1, #11]")
int main() {
    struct sigaction s{}; s.sa_sigaction = on; s.sa_flags = SA_SIGINFO; sigaction(SIGBUS, &s, nullptr);
    alignas(64) unsigned char b[256]; for (int i = 0; i < 256; ++i) b[i] = i * 37 + 11;
    int bad = 0; auto get = [&](const void* p, int n) { uint64_t v = 0; memcpy(&v, p, n); return v; };
    for (int o = 64; o < 96; ++o) {
        const unsigned char* p = b + o;
#define T(e, g) if ((e) != (g)) { ++bad; printf("%s at %d\n", #e, o); }
        T(l2(p), get(p, 2)) T(l4(p), get(p, 4)) T(l8(p), get(p, 8)) T(u2(p), get(p - 7, 2)) T(u4(p), get(p + 9, 4)) T(u8(p), get(p - 17, 8)) T(a8(p), get(p, 8)) T(a4(p), get(p, 4))
        T(s4(p), (uint64_t)(int64_t)(int32_t)get(p + 3, 4)) T(s2(p), (uint64_t)(uint32_t)(int32_t)(int16_t)get(p + 1, 2))
        unsigned char c[256], d[256];
#define W(f, off, n) memcpy(c, b, 256); memcpy(d, b, 256); { uint64_t v = 0x1122334455667788ull * o; f(c + o, v); memcpy(d + o + (off), &v, n); if (memcmp(c, d, 256)) { ++bad; printf("%s at %d\n", #f, o); } }
        W(w2, 0, 2) W(w4, 0, 4) W(w8, 0, 8) W(v2, 5, 2) W(v4, -3, 4) W(v8, 11, 8)
    }
    printf("%d wrong, %u accesses changed, %u other faults\n", bad, faults, others); return bad != 0;
}
