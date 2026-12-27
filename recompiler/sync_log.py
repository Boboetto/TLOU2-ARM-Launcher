"""sync_log.py <Part0385.cpp in> <out.cpp>: keeps the picture of a film with its sound

F_1b58a80 steers the speed of a film (0.8 to 1.25) after the sound: xmm0 = time of the sound,
[rdi + 0x3c8] = time of the film, [rdi + 0x318] = its speed. After a stop of several seconds
(loading, shaders built for the first time) 1.25 needs half a minute to catch up: more than half a
second behind, the film may run faster, at most twice as fast: more looks like a fast forward
(SHADPS4_FILM_CATCH_UP=0: as the game does it).
SHADPS4_TIME_LOG=1 prints how far the picture is behind."""
import sys
FUNCTION = """#include <cstdio>
#include <cstdlib>
#include <bit>
float rx_film_speed(float wanted, float limit, float behind) {
    static const bool faster = [] { const char* e = std::getenv("SHADPS4_FILM_CATCH_UP"); return !(e && e[0] == '0'); }();
    if (faster && limit > 1.f && behind > 0.5f) {
        const float more = limit + (behind - 0.5f) * 0.5f;
        limit = more < 2.f ? more : 2.f;
    }
    return rx::MinX86(wanted, limit);
}
void rx_sync_log(std::uint64_t film, float sound, float picture, float speed) {
    static const bool log = std::getenv("SHADPS4_TIME_LOG") != nullptr;
    if (!log) return;
    static int n = 0; static float worst = 0;
    const float behind = sound - picture;
    if (behind > worst || -behind > worst) worst = behind < 0 ? -behind : behind;
    if (++n % 30 == 0) { std::fprintf(stderr, "[sync] film %llx: sound %.2f s, picture %.2f s, behind %.3f s (worst %.3f), speed %.2f\\n", (unsigned long long)film, sound, picture, behind, worst, speed); worst = 0; }
}
"""
s = open(sys.argv[1]).read()
at = s.index("void F_1b58a80(rx::GuestContext* ctx) {")
mark = "    static_cast<void>(flags);\n"
i = s.index(mark, at) + len(mark)
call = "    rx_sync_log(r7, std::bit_cast<float>(static_cast<std::uint32_t>(v0.lo)), std::bit_cast<float>(rx::Load<std::uint32_t>(r7 + 0x3c8ull)), std::bit_cast<float>(rx::Load<std::uint32_t>(r7 + 0x318ull)));\n"
s = s[:i] + call + s[i:]
# the upper limit of the speed; xmm5 = how far the film is behind
j = s.index("rx_module_base + 0x1b58c4full + 0xd14601ull;", i)
old = "[](float a, float b) { return rx::MinX86(a, b); })"
j = s.index(old, j)
s = s[:j] + "[behind = std::bit_cast<float>(static_cast<std::uint32_t>(v5.lo))](float a, float b) { return rx_film_speed(a, b, behind); })" + s[j + len(old):]
k = s.index("namespace rx_guest {")
open(sys.argv[2], "w").write(s[:k] + FUNCTION + s[k:])
