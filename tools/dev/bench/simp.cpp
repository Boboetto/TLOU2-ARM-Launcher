// simp <dump folder> [frame]: how many triangles of a frame are left when every mesh is simplified on its own (SHADPS4_INDEX_DUMP).
// Only the index lists change, the vertices stay. Errors are relative to the size of the mesh. Nothing is written.
#include "meshoptimizer.h"
#include <array>
#include <atomic>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cmath>
#include <fstream>
#include <map>
#include <mutex>
#include <set>
#include <sstream>
#include <string>
#include <thread>
#include <tuple>
#include <vector>
using namespace std;
struct V { string addr; unsigned stride, count, fmt, num; bool inst; };
struct Mesh { string idx; int bits; long count, first, base; vector<V> v; map<string, pair<int, long>> passes; };
static float half(uint16_t h) { const int e = h >> 10 & 31, m = h & 1023; const float v = e == 31 ? NAN : e ? ldexpf(1024 + m, e - 25) : ldexpf(m, -24); return h >> 15 ? -v : v; }
static vector<char> file(const string& p) { ifstream f(p, ios::binary); return {istreambuf_iterator<char>(f), {}}; }
int main(int n, char** a) {
    const string dir = a[1]; const string want = n > 2 ? a[2] : "1"; const float errors[] = {0.001f, 0.003f, 0.01f, 0.02f};
    map<tuple<string, long, long, long>, Mesh> meshes; Mesh* cur = nullptr; bool fresh = false; string l; ifstream f(dir + "/draws.txt");
    while (getline(f, l)) {
        istringstream s(l); vector<string> w; for (string x; s >> x;) w.push_back(x);
        if (w.empty()) continue;
        if (w[0] == "V") { if (cur && fresh && w.size() >= 9) cur->v.push_back({w[1], (unsigned)stoul(w[3]), (unsigned)stoul(w[5]), (unsigned)stoul(w[7]), (unsigned)stoul(w[8]), w.back() == "instance"}); continue; }
        cur = nullptr; if (w.size() < 16 || w[5] != "4") continue;
        const long c = stol(w[9]), i = stol(w[11]); if (c <= 0 || c > 4000000 || i <= 0 || i > 100000) continue;
        auto [it, neu] = meshes.try_emplace({w[6], stol(w[13]), c, stol(w[15])}); cur = &it->second; fresh = true;
        if (neu) { cur->idx = w[6]; cur->bits = stoi(w[7]); cur->count = c; cur->first = stol(w[13]); cur->base = stol(w[15]); }
        if (w[0] != want) continue;
        auto& p = cur->passes[w[3]]; ++p.first; p.second += i;
    }
    vector<Mesh*> list; for (auto& [k, m] : meshes) if (!m.passes.empty()) list.push_back(&m);
    mutex mx; atomic<size_t> next{0}; map<string, array<double, 6>> sum; map<string, int> why; map<string, int> formats;
    const auto work = [&] {
        for (size_t k; (k = next++) < list.size();) {
            const Mesh& m = *list[k]; string bad; double left[4]; const V* pos = nullptr;
            for (const auto& v : m.v) if (!v.inst && (v.fmt == 12 || v.fmt == 13 || v.fmt == 14)) { pos = &v; if (ifstream(dir + "/" + v.addr + "_" + to_string(v.stride) + "_" + to_string(v.count) + ".vb")) break; }
            vector<unsigned> ix; vector<float> p; size_t nv = 0;
            if (!pos) bad = "no position";
            else {
                auto raw = file(dir + "/" + m.idx + "_" + to_string(m.first) + "_" + to_string(m.count) + ".i" + to_string(m.bits));
                auto vb = file(dir + "/" + pos->addr + "_" + to_string(pos->stride) + "_" + to_string(pos->count) + ".vb");
                if (raw.size() < size_t(m.count) * m.bits / 8) bad = "no index file";
                else if (vb.empty()) bad = "no vertex file";
                else {
                    nv = pos->count; ix.resize(m.count / 3 * 3); size_t top = 0;
                    for (size_t i = 0; i < ix.size(); ++i) { ix[i] = (m.bits == 16 ? ((uint16_t*)raw.data())[i] : ((uint32_t*)raw.data())[i]) + m.base; top = max<size_t>(top, ix[i]); }
                    if (top >= nv) bad = "index out of range";
                    else {
                        p.resize(nv * 3);
                        for (size_t i = 0; i < nv; ++i) for (int c = 0; c < 3; ++c) {
                            const char* at = vb.data() + i * pos->stride;
                            float x; if (pos->fmt == 12) { uint16_t q; memcpy(&q, at + 2 * c, 2); x = pos->num == 7 ? half(q) : pos->num == 0 ? q / 65535.f : int16_t(q) / 32767.f; } else memcpy(&x, at + 4 * c, 4);
                            p[i * 3 + c] = isfinite(x) ? x : 0;
                        }
                    }
                }
            }
            if (bad.empty()) { vector<unsigned> out(ix.size()); for (int e = 0; e < 4; ++e) left[e] = double(meshopt_simplify(out.data(), ix.data(), ix.size(), p.data(), nv, 12, 0, errors[e], 0, nullptr)) / 3; }
            lock_guard g(mx);
            if (!bad.empty()) ++why[bad]; else ++formats[to_string(pos->fmt) + "/" + to_string(pos->num)];
            for (auto& [name, q] : m.passes) { auto& s = sum[name]; const double t = double(m.count / 3) * q.second; s[0] += t; if (bad.empty()) { s[1] += t; for (int e = 0; e < 4; ++e) s[2 + e] += left[e] * q.second; } }
        }
    };
    vector<thread> t; for (int i = 0; i < 4; ++i) t.emplace_back(work); for (auto& x : t) x.join();
    printf("%zu meshes", list.size()); for (auto& [k, c] : why) printf(", %s: %d", k.c_str(), c); for (auto& [k, c] : formats) printf(", format %s: %d", k.c_str(), c);
    printf("\n%-16s %10s %10s | left at error 0.1%% 0.3%% 1%% 2%%\n", "pass", "triangles", "readable"); array<double, 6> all{};
    for (auto& [k, s] : sum) { for (int i = 0; i < 6; ++i) all[i] += s[i]; if (s[0] > 20000) printf("%-16s %10.0f %10.0f | %3.0f %% %3.0f %% %3.0f %% %3.0f %%\n", k.c_str(), s[0], s[1], 100 * s[2] / s[1], 100 * s[3] / s[1], 100 * s[4] / s[1], 100 * s[5] / s[1]); }
    printf("%-16s %10.0f %10.0f | %3.0f %% %3.0f %% %3.0f %% %3.0f %%\n", "all", all[0], all[1], 100 * all[2] / all[1], 100 * all[3] / all[1], 100 * all[4] / all[1], 100 * all[5] / all[1]);
}
