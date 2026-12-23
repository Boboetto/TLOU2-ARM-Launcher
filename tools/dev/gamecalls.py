# gamecalls.py <address,...>: call sites of functions in the game's code, with the text the function around them mentions first
import struct,re,sys
d=open('/home/armada/Progetti/TLOU2-ARM/work/rx/eboot.elf','rb').read(); code=d[0x4000:0x26a6000]
want={int(x,16) for x in sys.argv[1].split(',')}; r={w:[] for w in want}
for m in re.finditer(rb'[\xe8\xe9]',code):
    a=m.start()
    if a+5<=len(code):
        t=a+5+struct.unpack_from('<i',code,a+1)[0]
        if t in want: r[t].append(a)
for t,l in r.items(): print('%x: %d'%(t,len(l)),' '.join('%x'%a for a in l[:200]))
