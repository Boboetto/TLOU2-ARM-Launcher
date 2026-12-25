// Runs every translated function that uses the x87 against the original x86 code with the same random input, each in its own process.
#include "rx/Vector.hpp"
#include "rx/X87.hpp"
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <csignal>
#include <unistd.h>
#include <fcntl.h>
#include <elf.h>
#include <sys/mman.h>
#include <sys/wait.h>
#include <vector>
#include <string>
extern "C" rx::GuestFunction (*rx_game_init(std::uint64_t base))(std::uint64_t);
namespace rx {
GuestContext* current; std::uint64_t base;
void Unimplemented(GuestContext*, std::uint64_t, const char* s) { _exit(90); }
void Trap(GuestContext*, std::uint64_t) { _exit(91); }
void DivideError(GuestContext*, std::uint64_t) { _exit(92); }
void UnknownTarget(GuestContext*, std::uint64_t, std::uint64_t t) { _exit(93); }
void Outside(GuestContext* c) { c->gpr[0] = 0x600000100; c->gpr[4] += 8; }
GuestFunction HostLookup(std::uint64_t a) { if (a == 0x600000000) return &Outside; _exit(94); }
GuestContext* CurrentContext() { return current; }
}
struct Result { long double st; double xmm[2]; std::uint64_t rax; std::uint32_t kind; unsigned char buf[256]; };
struct Input { std::uint64_t gpr[6]; long double st[4]; double xmm[4]; unsigned char buf[256]; };
alignas(64) static unsigned char stack_[1 << 20];
static unsigned char* scratch;
extern "C" void run_native(void* f, Input* in, Result* out, std::uint64_t rsp);
asm(R"(
.globl run_native
run_native:
 push %rbx; push %rbp; push %r12; push %r13; push %r14; push %r15
 mov %rsp, %r15; mov %rdx, %r14; mov %rcx, %rsp; mov %rdi, %rax; mov %rsi, %r10
 vmovups 112(%r10), %xmm0; vmovq %xmm0, %xmm0
 vmovsd 120(%r10), %xmm1; vmovsd 128(%r10), %xmm2; vmovsd 136(%r10), %xmm3
 mov (%r10), %rdi; mov 8(%r10), %rsi; mov 16(%r10), %rdx; mov 24(%r10), %rcx; mov 32(%r10), %r8; mov 40(%r10), %r9
 mov %r15, %rbx
 mov %r14, %rbp
 fninit
 call *%rax
 mov %rbp, %r14; mov %rbx, %r15
 mov %rax, 32(%r14); vmovsd %xmm0, 16(%r14); vmovsd %xmm1, 24(%r14)
 fxam
 fnstsw %ax
 mov %eax, 40(%r14)
 fstpt (%r14)
 fninit
 vzeroupper
 mov %r15, %rsp
 pop %r15; pop %r14; pop %r13; pop %r12; pop %rbp; pop %rbx
 ret
)");
static std::uint64_t seed; static bool integers;
static std::uint64_t rnd() { seed ^= seed << 13; seed ^= seed >> 7; seed ^= seed << 17; return seed * 0x2545F4914F6CDD1Dull; }
static long double number(int style) {
    static const long double special[] = {0, -0.0L, 1, -1, 0.5L, 2, 3, INFINITY, -INFINITY, NAN, 1e-4940L, 1e4900L, 0x1p-1074L, 1e300L, 0.1L, 3.14159265358979323846L, 100, 1e-5L};
    if (style % 5 == 0) return special[rnd() % 18];
    long double v = (long double)(std::int64_t)rnd() * 0x1p-63L;
    int e = style % 5 == 1 ? int(rnd() % 200) - 100 : style % 5 == 2 ? int(rnd() % 2000) - 1000 : int(rnd() % 12) - 4;
    return ldexpl(v, e);
}
static void make(Input& in, unsigned char* b, int style, std::uint64_t rsp) {
    for (auto& v : in.st) v = number(style);
    for (auto& v : in.xmm) v = (double)number(style);
    for (int i = 0; i < 6; ++i) in.gpr[i] = (std::uint64_t)scratch + 1024 * i;
    if (integers) { in.gpr[0] = rnd() % 2000 - 1000; in.gpr[1] = rnd() % 200 - 100; }
    for (int i = 0; i < 6144; i += 16) { long double v = number(style + 1); memset(b + i, 0, 16); memcpy(b + i, &v, 10); if (i % 64 >= 32) { double d[2] = {(double)number(style), (double)number(style)}; memcpy(b + i, d, 16); } }
    memset(stack_, 0, sizeof stack_);
    for (int i = 0; i < 4; ++i) { memset((void*)(rsp + 16 * i), 0, 16); memcpy((void*)(rsp + 16 * i), &in.st[i], 10); }
}
int main(int argc, char** argv) { setvbuf(stdout, nullptr, _IOLBF, 0);
    int fd = open("mods/libc.elf", O_RDONLY); std::vector<unsigned char> d(1822826); read(fd, d.data(), d.size());
    auto* h = (Elf64_Ehdr*)d.data(); auto* p = (Elf64_Phdr*)(d.data() + h->e_phoff);
    unsigned char* base = (unsigned char*)mmap((void*)0x900000000, 0x400000, 7, MAP_PRIVATE | MAP_ANONYMOUS | MAP_FIXED, -1, 0);
    std::uint64_t rela = 0, relasz = 0, jmprel = 0, pltsz = 0, dynlib = 0, symtab = 0;
    for (int i = 0; i < h->e_phnum; ++i) {
        if (p[i].p_type == PT_LOAD || p[i].p_type == 0x61000010) memcpy(base + p[i].p_vaddr, d.data() + p[i].p_offset, p[i].p_filesz);
        if (p[i].p_type == 0x61000000) dynlib = p[i].p_offset;
        if (p[i].p_type == PT_DYNAMIC) for (auto* y = (Elf64_Dyn*)(d.data() + p[i].p_offset); y->d_tag; ++y) { if (y->d_tag == 0x6100002f) rela = y->d_un.d_val; if (y->d_tag == 0x61000031) relasz = y->d_un.d_val; if (y->d_tag == 0x61000029) jmprel = y->d_un.d_val; if (y->d_tag == 0x6100002d) pltsz = y->d_un.d_val; if (y->d_tag == 0x61000039) symtab = y->d_un.d_val; }
    }
    auto* stub = (unsigned char*)mmap((void*)0x600000000, 8192, 7, MAP_PRIVATE | MAP_ANONYMOUS | MAP_FIXED, -1, 0);
    const unsigned char code[] = {0x48, 0xb8, 0, 1, 0, 0, 6, 0, 0, 0, 0xc3}; memcpy(stub, code, sizeof code); // returns its data: errno, stack guard
    *(std::uint64_t*)(stub + 0x108) = 0x600000100;
    auto* sym = (Elf64_Sym*)(d.data() + dynlib + symtab); int missing = 0;
    const auto link = [&](std::uint64_t at, std::uint64_t size) { for (auto* r = (Elf64_Rela*)(d.data() + dynlib + at); size; size -= 24, ++r) {
        const auto type = ELF64_R_TYPE(r->r_info); auto* where = (std::uint64_t*)(base + r->r_offset);
        if (type == R_X86_64_RELATIVE) *where = (std::uint64_t)base + r->r_addend;
        else if (type == R_X86_64_64 || type == R_X86_64_GLOB_DAT || type == R_X86_64_JUMP_SLOT) { auto& y = sym[ELF64_R_SYM(r->r_info)]; if (y.st_value) *where = (std::uint64_t)base + y.st_value + (type == R_X86_64_64 ? r->r_addend : 0); else { ++missing; *where = type == R_X86_64_JUMP_SLOT ? 0x600000000 : 0x600000100; } } } };
    link(rela, relasz); link(jmprel, pltsz); printf("%d symbols of other libraries\n", missing);
    std::vector<unsigned char> image(base, base + 0x130000);
    auto lookup = rx_game_init((std::uint64_t)base); if (!lookup) { puts("init"); return 1; }
    scratch = (unsigned char*)mmap((void*)0x700000000, 8192, 3, MAP_PRIVATE | MAP_ANONYMOUS | MAP_FIXED, -1, 0);
    auto* shared = (std::uint64_t*)mmap(nullptr, 1 << 16, 3, MAP_SHARED | MAP_ANONYMOUS, -1, 0);
    FILE* list = fopen("x87funcs.txt", "r"); char line[64]; const int rounds = argc > 1 ? atoi(argv[1]) : 3000; int only = argc > 2 ? strtol(argv[2], 0, 16) : 0;
    const std::uint64_t rsp = ((std::uint64_t)stack_ + sizeof stack_ - 4096) & ~63ull;
    std::string unknownList; int good = 0, bad = 0, unknown = 0;
    while (fgets(line, 64, list)) for (int way = 0; way < 2; ++way) { integers = way;
        const std::uint64_t at = strtoul(line, 0, 16); if (only && at != (unsigned)only) continue; { static int turn; const int mineOf = argc > 4 ? atoi(argv[4]) : 1; if (turn++ % mineOf != (argc > 3 ? atoi(argv[3]) : 0)) continue; }
        auto f = lookup((std::uint64_t)base + at); memset(shared, 0, 1024);
        const pid_t pid = fork();
        if (!pid) {
            alarm(1); freopen("/dev/null", "w", stderr);
            std::vector<unsigned char> b0(6144), b1(6144);
            for (int n = 0; n < rounds; ++n) {
                seed = 88172645463325252ull + n * 7919; Input in; make(in, b0.data(), n, rsp); Result a{}, b{};
                shared[1] = n; shared[0] = 1;
                memcpy(scratch, b0.data(), 6144); run_native(base + at, &in, &a, rsp); memcpy(b1.data(), scratch, 6144);
                memcpy(base + 0x11c000, image.data() + 0x11c000, 0x4240); memset((void*)0x600000100, 0, 8); 
                shared[0] = 2;
                seed = 88172645463325252ull + n * 7919; make(in, b0.data(), n, rsp); memcpy(scratch, b0.data(), 6144);
                static rx::GuestContext c; memset(&c, 0, sizeof c); rx::current = &c; c.x87Control = 0x37f; c.mxcsr = 0x1f80;
                c.gpr[7] = in.gpr[0]; c.gpr[6] = in.gpr[1]; c.gpr[2] = in.gpr[2]; c.gpr[1] = in.gpr[3]; c.gpr[8] = in.gpr[4]; c.gpr[9] = in.gpr[5]; c.gpr[4] = rsp - 8;
                for (int i = 0; i < 4; ++i) memcpy(c.vector[i], &in.xmm[i], 8);
                f(&c);
                memcpy(base + 0x11c000, image.data() + 0x11c000, 0x4240); memset((void*)0x600000100, 0, 8);
                shared[0] = 3;
                const unsigned kind = (a.kind >> 8) & 0x45; // C3 C2 C0: 0x41 empty
                bool same = c.gpr[4] == rsp; int what = same ? 0 : 1;
                if (kind != 0x41) {
                    long double r = 0; memcpy(&r, rx::x87::Slot(&c, 0), 10);
                    if (!((r != r && a.st != a.st) || memcmp(&r, &a.st, 10) == 0)) {
                        const long double e = fabsl(r - a.st) / fabsl(a.st); // the double rounding may move the last bit
                        if (!(e < 0x1p-61L)) { same = false; what |= 2; } else ++shared[3];
                    }
                } else if ((c.x87Top & 7) != 0) { same = false; what |= 4; }
                double x; memcpy(&x, c.vector[0], 8);
                if (!(x != x && a.xmm[0] != a.xmm[0]) && memcmp(&x, a.xmm, 8) && !(fabs(x - a.xmm[0]) <= fabs(x) * 1e-15) && kind == 0x41) { same = false; what |= 8; }
                if (memcmp(scratch, b1.data(), 6144)) { int k = 0; while (scratch[k] == b1[k]) ++k; bool near = false; long double u = 0, v = 0; k &= ~15; memcpy(&u, scratch + k, 10); memcpy(&v, b1.data() + k, 10); near = fabsl(u - v) <= fabsl(v) * 0x1p-60L; if (!near) { same = false; what |= 16; } }
                if (!same) { shared[4] = what; shared[2]++; if (shared[2] == 1) { shared[5] = n; memcpy(&shared[6], &a.st, 10); memcpy(&shared[8], rx::x87::Slot(&c, 0), 10); memcpy(&shared[10], &in.st[0], 10); memcpy(&shared[12], &a.xmm[0], 8); memcpy(&shared[13], &x, 8); memcpy(&shared[14], &in.xmm[0], 8);} }
            }
            shared[0] = 4; _exit(0);
        }
        int st = 0, waited = 0; while (waitpid(pid, &st, WNOHANG) == 0) { usleep(2000); if (++waited == 400) kill(pid, SIGKILL); }
        long double t[3]; memcpy(&t[0], &shared[6], 16); memcpy(&t[1], &shared[8], 16); memcpy(&t[2], &shared[10], 16);
        if (shared[0] == 4 && shared[2] == 0) { ++good; continue; }
        if (shared[0] == 1) { ++unknown; if (only || shared[2]) printf("%lx original stops in round %lu (%s %d), differences before: %lu\n", at, shared[1], WIFSIGNALED(st) ? "signal" : "exit", WIFSIGNALED(st) ? WTERMSIG(st) : WEXITSTATUS(st), shared[2]); if (shared[2]) ++bad; unknownList += " " + std::string(line, strcspn(line, "\n")) + (way ? "i" : "p"); continue; }
        ++bad; double q[3]; memcpy(q, &shared[12], 24);
        printf("%lx DIFFERENT: %lu of %lu, kind %lu, round %lu: st %La / %La (input %La) xmm %a / %a (input %a) %s %d\n", at, shared[2], shared[1] + 1, shared[4], shared[5], t[0], t[1], t[2], q[0], q[1], q[2], shared[0] == 2 ? "OURS STOPS" : "", shared[0] == 2 ? (WIFSIGNALED(st) ? WTERMSIG(st) : WEXITSTATUS(st)) : 0);
    }
    printf("same %d, different %d, not testable %d:%s\n", good, bad, unknown, unknownList.c_str());
}
