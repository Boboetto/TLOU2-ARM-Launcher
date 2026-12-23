# ripref.py <from> <to>: every place in the game's code whose rip-relative operand lies in a range of variables (addresses without the module base)
import struct,sys,bisect,re
d=open('/home/armada/Progetti/TLOU2-ARM/work/rx/eboot.elf','rb').read(); c=d[0x4000:0x26a6000]; lo,hi=int(sys.argv[1],16),int(sys.argv[2],16)
out={}
# modrm with mod=00 rm=101: (b & 0xc7)==5, then disp32; the instruction may end 0, 1, 2 or 4 bytes after it
for m in re.finditer(rb'[\x05\x0d\x15\x1d\x25\x2d\x35\x3d]',c):
    a=m.start()
    if a+5>len(c): break
    v=struct.unpack_from('<i',c,a+1)[0]+a+5
    for imm in (0,1,2,4):
        if lo<=v+imm<=hi and (v+imm)%8==0 or (lo<=v+imm<=hi and imm==0): out.setdefault(v+imm,[]).append((a-2,imm)); break
for t in sorted(out): print('%x'%t,' '.join('%x'%a+('' if not i else '+%d'%i) for a,i in out[t][:40]))
