#!/usr/bin/env python3
# The game's own checks end in the trap int 0x41, where a console stops the game. The compiler left the
# code behind each trap in place, for a debugger to go on: here the game goes on too, after a line in the
# log (GuestCheck). In the probe that takes the light of the surface under a character, a hit of a ray that
# is not a number counts as no hit instead, the way out that the function has for that.
import re, sys
trap = re.compile(r'rx::Unimplemented\(ctx, (rx_module_base \+ 0x([0-9a-f]+)ull), "int 0x41"\);')
no_hit = {a: "L_1bf3a1f" for a in ("1bf3b2f", "1bf3beb", "1bf3f22", "1bf409c")}
places = 0
def go_on(m):
    global places
    places += 1
    label = no_hit.get(m[2])
    return f"rx::GuestCheck(ctx, {m[1]});" + (f" goto {label};" if label else "")
for path in sys.argv[1:]:
    old = open(path).read()
    new = trap.sub(go_on, old)
    for address, label in no_hit.items():
        if f"0x{address}ull); goto" in new and f"\n{label}:;" not in new:
            sys.exit(f"{path}: {label} is missing")
    if new != old:
        open(path, "w").write(new)
print("checks that let the game go on:", places)
