# exp.py <elf> <aerolib.inl> <name,name...>: address and size of functions and data that a module of the console exports
import struct,sys,re
d=open(sys.argv[1],"rb").read(); names=dict(re.findall(r'STUB\("([^"]+)",\s*([^)\s]+)\)',open(sys.argv[2]).read()))
phoff=struct.unpack_from("<Q",d,32)[0]; n=struct.unpack_from("<H",d,56)[0]; ph=[struct.unpack_from("<IIQQQQQQ",d,phoff+56*i) for i in range(n)]
dyn=next(p for p in ph if p[0]==2); dl=next(p for p in ph if p[0]==0x61000000)
t={}
for i in range(0,dyn[5],16):
    k,v=struct.unpack_from("<QQ",d,dyn[2]+i); t[k]=v
b=dl[2]; sym=b+t[0x61000039]; cnt=t[0x6100003f]//24; st=b+t[0x61000035]
for i in range(cnt):
    nm,info,oth,sh,val,size=struct.unpack_from("<IBBHQQ",d,sym+24*i); s=d[st+nm:d.index(b"\0",st+nm)].decode("latin1"); nid=s.split("#")[0]; r=names.get(nid,nid)
    if val and any(re.search(w,r) for w in sys.argv[3].split(",")): print("%x %5x type %d %s %s"%(val,size,info&15,nid,r))
print([(hex(p[0]),hex(p[2]),hex(p[3]),hex(p[5])) for p in ph if p[0] in (1,0x61000010)])
