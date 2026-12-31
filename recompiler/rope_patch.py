#!/usr/bin/env python3
# The solver of ropes (rope2.cpp in the game) moves a point into its limits again and again until it stays in place. With
# a value that is not a number this never ends, and the picture stands still for ever. Here it ends after
# 1000 rounds: a point that is not a number goes back to its place of the step before, and the first
# cases are written to the log with their values.
import sys
HELPER = '''
#include <cmath>
#include <cstdio>
namespace {
unsigned rx_rope_rounds_logged = 0;
bool rx_rope_give_up(std::uint64_t rope, std::uint64_t frame, std::uint64_t point) {
    const auto* before = reinterpret_cast<const float*>(rx::Load<std::uint64_t>(rope + 0x1c8) + point * 16);
    auto* place = reinterpret_cast<float*>(rx::Load<std::uint64_t>(rope + 0x1b0) + point * 16);
    const auto* low = reinterpret_cast<const float*>(frame - 0x230);
    const auto* high = reinterpret_cast<const float*>(frame - 0x220);
    if (rx_rope_rounds_logged++ < 8) {
        std::fprintf(stderr, "[rope] point %llu does not settle: now %g %g %g, before %g %g %g, limits %g %g %g to %g %g %g\\n",
                     static_cast<unsigned long long>(point), place[0], place[1], place[2], before[0], before[1], before[2],
                     low[0], low[1], low[2], high[0], high[1], high[2]);
    }
    if (!(std::isfinite(place[0]) && std::isfinite(place[1]) && std::isfinite(place[2])) &&
        std::isfinite(before[0]) && std::isfinite(before[1]) && std::isfinite(before[2])) {
        for (int i = 0; i < 4; ++i) place[i] = before[i];
    }
    return true;
}
}
'''

def patch(path):
    text = open(path).read()
    start = text.find("\nvoid F_211d9e0(")
    if start < 0 or "rx_rope_give_up" in text:
        return
    end = text.index("\n}\n", start)
    body = text[start:end]
    def change(body, old, new):
        if body.count(old) != 1:
            sys.exit(f"{path}: {body.count(old)} places for {old!r}")
        return body.replace(old, new)
    brace = body.index("{") + 1
    body = body[:brace] + "\n    unsigned rx_rounds = 0;" + body[brace:]
    body = change(body, "\nL_211db80:;", "\n    rx_rounds = 0;\nL_211db80:;")
    body = change(body, "    goto L_211db80;\n",
                  "    if (++rx_rounds < 1000 || !rx_rope_give_up(r7, r5, static_cast<std::uint32_t>(r12))) goto L_211db80;\n")
    space = text.index("\nnamespace rx_guest {")
    if space > start:
        sys.exit(f"{path}: the namespace begins too late")
    open(path, "w").write(text[:space] + "\n" + HELPER + text[space:start] + body + text[end:])
    print("the rope solver gives up after 1000 rounds:", path)

for path in sys.argv[1:]:
    patch(path)
