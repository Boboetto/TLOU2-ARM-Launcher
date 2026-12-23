# midjump.py <Part*.cpp>: direct jumps to addresses that are not the start of a translated function
import re,sys
head=re.compile(r"^void F_([0-9a-f]+)\(rx::GuestContext\* ctx\) \{",re.M); starts=set(); jumps=[]
texts=[open(p).read() for p in sys.argv[1:]]
for t in texts: starts.update(head.findall(t))
for t in texts:
    at=[(m.start(),m.group(1)) for m in head.finditer(t)]+[(len(t),None)]
    for (b,name),(e,_) in zip(at,at[1:]):
        for m in re.finditer(r"rx::Dispatch\(ctx, rx_module_base \+ 0x([0-9a-f]+)(?:ull)?, rx_module_base \+ 0x([0-9a-f]+)(?:ull)?\);( return;)?",t[b:e]):
            if m.group(2) not in starts and m.group(1) != m.group(2): jumps.append((name,m.group(1),m.group(2),"jump" if m.group(3) else "call"))
print(len(starts),"functions,",len(jumps),"to elsewhere"); [print(*j) for j in jumps[:40]]
