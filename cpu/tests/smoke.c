// SPDX-License-Identifier: GPL-2.0-or-later
// Smoke test of libshadguestcpu: x86-64 code run by FEXCore calls back into a native function.
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
#include "guest_cpu.h"

static void *low_map(size_t size, int prot) {
    void *p = mmap((void *)0x100000000ULL, size, prot, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    return p == MAP_FAILED ? NULL : p;
}
static long host_mul(long a, long b) { return a * b; }
static double host_scale(double x, long k) { return x * (double)k; }

int main(void) {
    guest_cpu_init(low_map);
    unsigned char *code = mmap((void *)0x200000000ULL, 4096, PROT_READ | PROT_WRITE | PROT_EXEC,
                               MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    guest_cpu_code((uintptr_t)code, 4096);
    // f1(a, b) = a + b:  lea rax, [rdi + rsi]; ret
    static const unsigned char f1[] = {0x48, 0x8d, 0x04, 0x37, 0xc3};
    memcpy(code, f1, sizeof(f1));
    uint64_t args[2] = {40, 2};
    uint64_t r1 = guest_cpu_call((uintptr_t)code, 2, args);
    // f2(a, b) = host_mul(a, b) + 1: sub rsp,8; mov rax, imm64; call rax; add rsp,8; inc rax; ret
    uintptr_t stub = guest_cpu_host_function((void *)host_mul);
    unsigned char *f2 = code + 64;
    unsigned char seq[] = {0x48, 0x83, 0xec, 0x08, 0x48, 0xb8, 0, 0, 0, 0, 0, 0, 0, 0,
                           0xff, 0xd0, 0x48, 0x83, 0xc4, 0x08, 0x48, 0xff, 0xc0, 0xc3};
    memcpy(seq + 6, &stub, 8);
    memcpy(f2, seq, sizeof(seq));
    uint64_t args2[2] = {6, 7};
    uint64_t r2 = guest_cpu_call((uintptr_t)f2, 2, args2);
    // f3(x in xmm0, k in rdi) = host_scale(x, k): sub rsp,8; mov rax, imm64; call rax; add rsp,8; ret
    uintptr_t stub3 = guest_cpu_host_function((void *)host_scale);
    unsigned char *f3 = code + 128;
    unsigned char seq3[] = {0x48, 0x83, 0xec, 0x08, 0x48, 0xb8, 0, 0, 0, 0, 0, 0, 0, 0,
                            0xff, 0xd0, 0x48, 0x83, 0xc4, 0x08, 0xc3};
    memcpy(seq3 + 6, &stub3, 8);
    memcpy(f3, seq3, sizeof(seq3));
    double x = 1.5; __uint128_t v = 0, vr = 0; memcpy(&v, &x, 8);
    uint64_t k = 4;
    guest_cpu_call_ex((uintptr_t)f3, 1, &k, 1, &v, &vr);
    double r3; memcpy(&r3, &vr, 8);
    printf("f1=%llu (42) f2=%llu (43) f3=%g (6)\n", (unsigned long long)r1, (unsigned long long)r2, r3);
    return !(r1 == 42 && r2 == 43 && r3 == 6.0);
}
