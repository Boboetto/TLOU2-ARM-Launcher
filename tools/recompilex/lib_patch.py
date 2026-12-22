#!/usr/bin/env python3
"""lib_patch.py <addresses|-> <Part*.cpp>: prepares the translated functions of a library of the game.

Left to the JIT: functions with an instruction rx cannot translate (int 0x41 and 0x44 are assertion traps)
and those listed (setjmp, longjmp, C++ exceptions: they leave a function in another way than returning).
libc: the memory and string functions that rx cannot translate, or that jump into the middle of memcpy, are
the ones of the host."""
import re
import sys

P = "reinterpret_cast<char*>(ctx->gpr[%d])"
A, B, N, R = P % 7, P % 6, "ctx->gpr[2]", "ctx->gpr[0] = reinterpret_cast<std::uint64_t>(%s);"
host = {
    "44150": R % f"__builtin_memcpy({A}, {B}, {N})",   # memcpy
    "44110": R % f"__builtin_memmove({A}, {B}, {N})",  # memmove
    "440d0": f"__builtin_memmove({B}, {A}, {N});",     # bcopy
    "44040": R % f"__builtin_memchr({A}, int(ctx->gpr[6]), {N})",
    "44b80": R % f"__builtin_strchr({A}, int(ctx->gpr[6]))",
    "44f80": R % f"__builtin_strrchr({A}, int(ctx->gpr[6]))",
    "44c00": f"ctx->gpr[0] = __builtin_strlen({A});",
    "44c60": f"ctx->gpr[0] = std::uint32_t(__builtin_strncmp({A}, {B}, {N}));",
    "44d30": R % f"__builtin_strncpy({A}, {B}, {N})",
} if sys.argv[1] != "-" else {}
listed = set(sys.argv[1].split(",")) - {"-"}
bad = re.compile(r"rx::Unimplemented\(ctx, rx_module_base \+ 0x[0-9a-f]+ull, \"(?!int 0x4[14]\b)")
head = re.compile(r"^void F_([0-9a-f]+)\(rx::GuestContext\* ctx\) \{$")
total, found, replaced = 0, set(), set()
for path in sys.argv[2:]:
    lines = open(path).read().split("\n")
    starts = [i for i, l in enumerate(lines) if head.match(l)]
    changed = False
    for n, i in enumerate(starts):
        end = starts[n + 1] if n + 1 < len(starts) else len(lines)
        addr = head.match(lines[i]).group(1)
        if addr in host:
            lines[i] += f" {{ {host[addr]} ctx->gpr[4] += 8; return; }}"
            changed = True
            replaced.add(addr)
        elif addr in listed or any(bad.search(l) for l in lines[i:end]):
            lines[i] += f" rx::HostLookup(rx_module_base + 0x{addr}ull)(ctx); return;"
            total += 1
            changed = True
            found.add(addr)
    if changed:
        open(path, "w").write("\n".join(lines))
print(total, "functions left to the JIT; listed but not found:", sorted(listed - found), "from the host:", len(replaced), "of", len(host))
