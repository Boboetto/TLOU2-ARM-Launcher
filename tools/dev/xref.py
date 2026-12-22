# xref.py <address,address...> <Part*.cpp>: the translated functions that use a variable of the game, with the line that follows
import re,sys
want={int(a,16) for a in sys.argv[1].split(',')}; head=re.compile(r"^void F_([0-9a-f]+)\("); pat=re.compile(r"rx_module_base \+ 0x([0-9a-f]+)ull \+ 0x([0-9a-f]+)ull")
for p in sys.argv[2:]:
    f=None; L=open(p).read().split('\n')
    for i,l in enumerate(L):
        m=head.match(l)
        if m: f=m[1]; continue
        if 'rx_module_base + 0x' in l:
            for m in pat.finditer(l):
                a=int(m[1],16)+int(m[2],16)
                if a in want: print(f"{a:x} F_{f} at {m[1]}: {L[i+1].strip()[:110]}")
