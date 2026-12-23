"""lod_patch.py <Part0374.cpp in> <out.cpp>: choice of the detail of background models (F_1a82120, UpdateLodInfos)

The distance goes through rx_lod_distance() before the game looks it up in the model's list of
limits. SHADPS4_LOD_SCALE=1.5 takes the lighter versions earlier: 13 % fewer depth vertices in the
forest of the prologue. A model that the game itself still draws never disappears."""
import sys

FUNCTION = """#include <cstdlib>
float rx_lod_distance(float distance, const float* limits, unsigned count) {
    static const float scale = [] { const char* e = std::getenv("SHADPS4_LOD_SCALE"); const float v = e ? std::atof(e) : 1.f; return v >= 0.25f && v <= 8.f ? v : 1.f; }();
    const float scaled = distance * scale;
    if (count != 0 && scaled > distance) {
        const float last = limits[count - 1];
        if (scaled >= last) return distance < last ? __builtin_nextafterf(last, 0.f) : distance;
    }
    return scaled;
}
"""
s = open(sys.argv[1]).read()
at = s.index("void F_1a82120(rx::GuestContext* ctx) {")
i = s.index("+ 0x1ac0ull;", at)
i = s.index("+ 0xf0ull;", i)
i = s.index("static_cast<std::uint64_t>(r5) + 0xffffffffffffffccull;", i)
old = "[](float a, float b) { return a * b; })"
j = s.index(old, i)
assert j - i < 400
s = s[:j] + "[&](float a, float b) { return rx_lod_distance(a * b, reinterpret_cast<const float*>(r1), static_cast<std::uint16_t>(r9)); })" + s[j + len(old):]
k = s.index("namespace rx_guest {")
open(sys.argv[2], "w").write(s[:k] + FUNCTION + s[k:])
