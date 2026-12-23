"""dt_patch.py <Part0323.cpp in> <out.cpp>: longest time step of the game (F_16eea30, the frame state's time)

The game never lets a frame count for more than 1 / "Minimum Framerate". Below that rate its clocks,
films and movements run slower than the sound, which goes on in real time: the picture falls behind.
SHADPS4_MIN_FPS=<n> replaces the limit (0 or not set: the game's own value)."""
import sys

FUNCTION = """#include <cstdio>
#include <cstdlib>
float rx_min_framerate(float own) {
    static const float wanted = [] { const char* e = std::getenv("SHADPS4_MIN_FPS"); return e ? static_cast<float>(std::atof(e)) : 0.f; }();
    static bool told = false;
    if (!told) { told = true; std::fprintf(stderr, "[time] the game's minimum frame rate: %g, used: %g\\n", own, wanted > 0.f && wanted < own ? wanted : own); }
    return wanted > 0.f && wanted < own ? wanted : own;
}
void rx_time_step(float used, float real) {
    static const bool log = std::getenv("SHADPS4_TIME_LOG") != nullptr;
    if (!log) return;
    static float sum_used = 0, sum_real = 0; static int n = 0;
    sum_used += used; sum_real += real;
    if (++n == 100) { std::fprintf(stderr, "[time] 100 frames: game %.2f s, real %.2f s\\n", sum_used, sum_real); n = 0; sum_used = sum_real = 0; }
}
"""
s = open(sys.argv[1]).read()
at = s.index("void F_16eea30(rx::GuestContext* ctx) {")
i = s.index("rx_module_base + 0x16eea65ull + 0x117baf3ull;", at)
i = s.index("static_cast<std::uint64_t>(r14) + 0x20ull;", i)
old = "[](float a, float b) { return a / b; })"
j = s.index(old, i)
assert j - i < 400
s = s[:j] + "[](float a, float b) { return a / rx_min_framerate(b); })" + s[j + len(old):]
# the final step, just before the ten clocks advance: [r14 + 0xc] against the real time at [r14 + 0x10]
m = s.index("rx_module_base + 0x16eed", j) if False else None
i = s.index("static_cast<std::uint64_t>(r14) + 0x177f0ull;", j)
i = s.index("static_cast<std::uint64_t>(r14) + 0x177f0ull;", i + 10)
b = s.rindex("    {\n", 0, i)
s = s[:b] + "    rx_time_step(std::bit_cast<float>(rx::Load<std::uint32_t>(static_cast<std::uint64_t>(r14) + 0xcull)), std::bit_cast<float>(rx::Load<std::uint32_t>(static_cast<std::uint64_t>(r14) + 0x10ull)));\n" + s[b:]
k = s.index("namespace rx_guest {")
open(sys.argv[2], "w").write(s[:k] + "#include <bit>\n" + FUNCTION + s[k:])
