#!/bin/bash
# strs.sh <start> <end>: calls, and the texts the game's code between two addresses refers to
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/scratch}; bash $S/dis.sh $1 $2 > $S/strs.asm; python3 -I - $S/strs.asm ${3:-text} <<'E'
import re,sys
d=open("/home/armada/Progetti/TLOU2-ARM/work/rx/eboot.elf","rb").read()
def text(a):
    b=d[a+0x4000:a+0x4000+110]; e=b.find(b'\0'); 
    return b[:e].decode() if e>3 and all(9<=c<127 for c in b[:e]) else None
for l in open(sys.argv[1]):
    m=re.search(r'# 0x([0-9a-f]+)',l)
    if m and 'lea' in l:
        t=text(int(m[1],16))
        if t: print(l.split(':')[0].strip(),repr(t)); continue
    if sys.argv[2]=='all' and 'call' in l: print(l.split(':')[0].strip(),l.split('\t')[1].strip())
E
