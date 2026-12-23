"""icon_patch.py <Part0357.cpp in> <out.cpp>: pictures of the buttons (F_19615c0, name -> picture)

The game's table holds up to three versions of a picture, for 2160, 1440 and 1080 lines. The disc has
most of the pictures in text (buttons of the controller) for 1440 lines only, marked with -1 in the
first place, and the game showed "?" for them. Such a picture is now asked for in that version."""
import sys

FUNCTION = """static bool rx_only_for_1440(const char* name) {
    std::uint64_t hash = 0xcbf29ce484222325ull;
    for (; *name; ++name) hash = (hash ^ static_cast<unsigned char>(*name)) * 0x100000001b3ull;
    const auto buckets = *reinterpret_cast<const std::uint64_t*>(rx_module_base + 0x3f53e38);
    const auto count = *reinterpret_cast<const std::uint32_t*>(rx_module_base + 0x3f53ec8);
    if (!buckets || !count) return false;
    const auto at = [](std::uint64_t address) { return *reinterpret_cast<const std::uint64_t*>(address); };
    const std::uint64_t end = at(buckets + count * 8ull);
    int steps = 0;
    for (auto node = at(buckets + static_cast<std::uint32_t>(hash) % count * 8ull); node && node != end && steps < 4096; node = at(node), ++steps)
        if (at(node + 0x10) == hash) return at(node + 0x18) == ~0ull && at(node + 0x20) != 0 && at(node + 0x20) != ~0ull;
    return false;
}
"""
s = open(sys.argv[1]).read()
head = "void F_19615c0(rx::GuestContext* ctx) {\n"
assert s.count(head) == 1
s = s.replace(head, FUNCTION + head + "    if (rx_only_for_1440(reinterpret_cast<const char*>(ctx->gpr[7]))) ctx->gpr[6] = 2;\n")
open(sys.argv[2], "w").write(s)
