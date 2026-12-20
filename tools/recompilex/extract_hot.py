#!/usr/bin/env python3
"""Copy the named RecompileX functions (one per line in hot.txt) into Hot.cpp.
The original Part objects keep their copies; link with those symbols weakened so the
optimized copies win (same semantics, only speed differs)."""
import re, sys, glob, os
names = [l.split()[0] for l in open(sys.argv[1]) if l.strip()]
want = set(names)
out = ["#include \"Module.hpp\"\n\nnamespace rx_guest {\n\n"]
found = {}
for part in sorted(glob.glob("Part*.cpp")):
    if part in ("Part0003.cpp", "Part0003fast.cpp"):
        continue  # superseded by Part0003a/b
    src = open(part).read().split("\n")
    i = 0
    while i < len(src):
        m = re.match(r"^void (F_[0-9a-f]+)\(rx::GuestContext\* ctx\) \{$", src[i])
        if m and m.group(1) in want and m.group(1) not in found:
            j = i + 1
            while src[j] != "}":
                j += 1
            out.append("\n".join(src[i:j + 1]) + "\n\n")
            found[m.group(1)] = (part, j - i)
            i = j
        i += 1
out.append("} // namespace rx_guest\n")
open(sys.argv[2] if len(sys.argv) > 2 else "Hot.cpp", "w").write("".join(out))
for n in names:
    print(n, *found.get(n, ("MISSING", 0)))
