#!/usr/bin/env python3
"""Recipe patch: threads that wait for a spin lock rest, and constants are read without an order.

The game's locks are loops of `pause; cmp [lock],0; jne`. Translated plainly they turn at full speed,
several workers at once (in the garage scene of the prologue 18 % of the time in the game's own code).
rx_pause_on() lets the core rest until the lock's cache line changes. Numbers from the read-only part
of the game file are written into the code.

usage: pause_patch.py <game.elf> <Part*.cpp ...>   (changes the files)"""
import re
import struct
import sys

elf = open(sys.argv[1], "rb").read()
phoff, phentsize, phnum = struct.unpack_from("<Q", elf, 32)[0], *struct.unpack_from("<HH", elf, 54)
constant = []
for i in range(phnum):
    kind, flags, _, vaddr, _, filesz, memsz = struct.unpack_from("<IIQQQQQ", elf, phoff + i * phentsize)
    if kind == 1 and not flags & 2:
        constant.append((vaddr, vaddr + filesz, struct.unpack_from("<Q", elf, phoff + i * phentsize + 8)[0] - vaddr))
wait = re.compile(r"(L_[0-9a-f]+):;\n    \{\n    \}\n((?:L_[0-9a-f]+:;\n)?)(    \{\n    const std::uint64_t ea = ([^\n]*);\n"
                  r"    static_cast<void>\(ea\);\n    [^\n]*rx::LoadShared<(std::uint(?:8|16|32|64)_t)>\(ea\)[^\n]*\n    \}\n"
                  r"    \{\n    if \([^\n]*\) \{\n    goto \1;\n)")
fixed = re.compile(r"(    const std::uint64_t ea = rx_module_base \+ (0x[0-9a-f]+)ull \+ (0x[0-9a-f]+)ull;\n    static_cast<void>\(ea\);\n)([^\n]*\n)")
waits = reads = 0


def read(m):
    global reads
    target = (int(m[2], 16) + int(m[3], 16)) & (1 << 64) - 1
    found = next((c for c in constant if c[0] <= target and target + 8 <= c[1]), None)
    if not found or "Atomic" in m[4]:
        return m[0]

    def value(load):
        global reads
        reads += 1
        size = int(load[1]) // 8
        return f"std::uint{load[1]}_t{{{int.from_bytes(elf[found[2] + target:][:size], 'little'):#x}ull}}"

    return m[1] + re.sub(r"rx::Load(?:Shared)?<std::uint(8|16|32|64)_t>\(ea\)", value, m[4])


for path in sys.argv[2:]:
    src = open(path).read()
    if "rx_pause_on" in src:
        sys.exit(f"{path}: already patched")
    out, n = wait.subn(lambda m: f"{m[1]}:;\n    {{ rx_pause_on({m[4]}, sizeof({m[5]})); }}\n{m[2]}{m[3]}", src)
    waits += n
    out = fixed.sub(read, out)
    if out != src:
        open(path, "w").write(out)
print(f"{waits} waits, {reads} reads of constants")
