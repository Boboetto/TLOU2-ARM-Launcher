// snap <file.snap>...: runs a saved call of a CPU shader outside of the game and compares its results with the GPU's
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <map>
#include <memory>
#include <vector>
#include <array>
#include <sys/mman.h>
#include "gcn_wave.h"
namespace Gcn {
thread_local std::vector<u64>* g_table_pages = nullptr;
#define GCN_SHADER(h) void Shader_##h(Wave&);
#include "list.inc"
#undef GCN_SHADER
}
using namespace Gcn;
int main(int argc, char** argv) {
    static Group group; static std::array<Wave, 4> waves;
    asm volatile("msr fpcr, %0" : : "r"(u64{1} << 24));
    for (int f = 1; f < argc; ++f) {
        std::ifstream in{argv[f], std::ios::binary};
        struct { u64 hash; u32 user[16], threads[3], groups[3], settings; char magic[4]; } h;
        in.read((char*)&h, sizeof(h));
        std::map<u64, bool> mapped;
        struct Range { u64 kind, address, size; std::vector<u8> data; };
        std::vector<Range> ranges;
        Range r;
        while (in.read((char*)&r.kind, 24)) {
            r.data.resize(r.size); in.read((char*)r.data.data(), r.size); ranges.push_back(r);
        }
        for (auto& x : ranges) for (u64 p = x.address >> 12; p <= (x.address + x.size - 1) >> 12; ++p)
            if (!mapped[p]) { mapped[p] = true;
                if (mmap((void*)(p << 12), 4096, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_FIXED, -1, 0) == MAP_FAILED) { perror("mmap"); return 1; } }
        const auto reset = [&] { for (auto& x : ranges) if (x.kind < 2) memcpy((void*)x.address, x.data.data(), x.size); };
        void (*func)(Wave&) = nullptr;
#define GCN_SHADER(n) if (h.hash == 0x##n) func = Shader_##n;
#include "list.inc"
        const u32 threads = h.threads[0] * h.threads[1] * h.threads[2], nw = (threads + 63) / 64;
        double best = 1e9;
        for (int round = 0; round < 20; ++round) {
            reset();
            const auto t0 = std::chrono::steady_clock::now();
            group.lds_dwords = (h.settings >> 15 & 511) * 128; memset(group.lds, 0, group.lds_dwords * 4);
            for (u32 n = 0; n < nw; ++n) {
                Wave& w = waves[n]; memset(&w, 0, sizeof(w)); w.group = &group;
                const u32 nu = h.settings >> 1 & 31; memcpy(w.s, h.user, nu * 4);
                for (u32 l = 0; l < 64; ++l) w.v[0][l] = n * 64 + l;
                SetExec(w, ~0ull);
            }
            for (bool left = true; left;) { left = false; for (u32 n = 0; n < nw; ++n) if (!waves[n].done) { func(waves[n]); left |= !waves[n].done; } }
            best = std::min(best, std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count());
        }
        u64 sum = 14695981039346656037ull;
        for (auto& x : ranges) if (x.kind == 2) for (u64 i = 0; i < x.size / 4; ++i) sum = (sum ^ ((u32*)x.address)[i]) * 1099511628211ull;
        printf("%s: %.3f ms sum %016llx\n", argv[f], best, (unsigned long long)sum);
        int k = 0;
        for (auto& x : ranges) if (x.kind == 2) {
            const Range* b = nullptr; for (auto& y : ranges) if (y.kind == 1 && y.address == x.address && y.size == x.size) b = &y;
            const u32* a = (u32*)x.address; const u32* g = (u32*)x.data.data(); const u32* o = (u32*)b->data.data();
            u32 diff = 0, changed = 0, mine = 0; int first = -1; double worst = 0;
            for (u32 i = 0; i < x.size / 4; ++i) { changed += g[i] != o[i]; mine += a[i] != o[i];
                const double p = F(a[i]), q = F(g[i]), by = std::abs(p - q) / std::max({std::abs(p), std::abs(q), 1e-3});
                if (a[i] != g[i] && !(by <= 1e-3)) { if (first < 0) first = i; ++diff; } if (a[i] != g[i]) worst = std::max(worst, by == by ? by : 9.0); }
            printf("  %2d %llx+%llx differs %u, changed gpu %u cpu %u, worst %.2g", k++, (unsigned long long)x.address, (unsigned long long)x.size, diff, changed, mine, worst);
            if (first >= 0) printf(" [%d] before %08x cpu %08x (%g) gpu %08x (%g)", first, o[first], a[first], F(a[first]), g[first], F(g[first]));
            puts("");
        }
    }
}
