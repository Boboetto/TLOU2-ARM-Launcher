#!/usr/bin/env python3
# Translated functions that contain an instruction rx cannot translate (other than the int 0x41
# assertion trap) run on the JIT instead: their body starts with a jump to the fallback.
import re, sys
bad = re.compile(r"rx::Unimplemented\(ctx, rx_module_base \+ 0x[0-9a-f]+ull, \"(?!int 0x41)")
head = re.compile(r"^void F_([0-9a-f]+)\(rx::GuestContext\* ctx\) \{$")
for path in sys.argv[1:]:
    lines = open(path).read().split("\n")
    starts = [i for i, l in enumerate(lines) if head.match(l)]
    patched = []
    for n, i in enumerate(starts):
        end = starts[n + 1] if n + 1 < len(starts) else len(lines)
        if any(bad.search(l) for l in lines[i:end]):
            addr = head.match(lines[i]).group(1)
            lines[i] += f" rx::UnknownTarget(ctx, 0, rx_module_base + 0x{addr}ull); return;"
            patched.append(addr)
    if patched:
        open(path, "w").write("\n".join(lines))
    print(path, "fallback:", " ".join(patched))
