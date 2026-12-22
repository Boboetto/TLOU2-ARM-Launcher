# plt.py <elf> <aerolib.inl> <plt address,...>: name of the imported function behind a PLT stub
import struct,sys,re
d=open(sys.argv[1],"rb").read(); names=dict(re.findall(r'STUB\("([^"]+)",\s*(\w+)\)',open(sys.argv[2]).read()))
phoff=struct.unpack_from("<Q",d,32)[0]; n=struct.unpack_from("<H",d,56)[0]; ph=[struct.unpack_from("<IIQQQQQQ",d,phoff+56*i) for i in range(n)]
dyn=next(p for p in ph if p[0]==2); dl=next(p for p in ph if p[0]==0x61000000)
tags={}
for o in range(dyn[2],dyn[2]+dyn[5],16):
    t,v=struct.unpack_from("<QQ",d,o); tags.setdefault(t,v)
base=dl[2]; sym=base+tags[0x61000039]; st=base+tags[0x61000035]; rel=base+tags[0x61000029]; rs=tags[0x6100002d]
slot={}
for o in range(rel,rel+rs,24):
    off,info,add=struct.unpack_from("<QQq",d,o); slot[off]=info>>32
def foff(a): return next(p[2]+a-p[3] for p in ph if p[0] in(1,0x61000010) and p[3]<=a<p[3]+p[5])
for a in sys.argv[3].split(","):
    a=int(a,16); o=foff(a); rip=struct.unpack_from("<i",d,o+2)[0]; g=a+6+rip
    s=slot.get(g); nm=struct.unpack_from("<I",d,sym+24*s)[0] if s is not None else None
    if nm is None: print(hex(a),"slot",hex(g),"?"); continue
    x=d[st+nm:d.index(b"\0",st+nm)].decode(); print(hex(a),x,names.get(x.split("#")[0]))
