"""exports.py <elf> <aerolib.inl> <words>: functions the module exports whose name contains one of the words: elf address, name"""
import struct,sys,re
d=open(sys.argv[1],'rb').read(); names=dict(re.findall(r'STUB\("([^"]+)", ([^)]+)\)',open(sys.argv[2]).read())); words=sys.argv[3].split(',')
phoff=struct.unpack_from('<Q',d,0x20)[0]; phn=struct.unpack_from('<H',d,0x38)[0]
ph=[struct.unpack_from('<IIQQQQQQ',d,phoff+56*i) for i in range(phn)]
dyn=next(p for p in ph if p[0]==2); data=next(p for p in ph if p[0]==0x61000000)[2]; t={}
for i in range(dyn[2],dyn[2]+dyn[5],16):
    k,v=struct.unpack_from('<qQ',d,i); t.setdefault(k,v)
sym=data+t[0x61000039]; size=t[0x6100003f]; st=data+t[0x61000035]
for i in range(sym,sym+size,24):
    n,info,other,shn,val,sz=struct.unpack_from('<IBBHQQ',d,i)
    if val==0: continue
    s=d[st+n:d.index(b'\0',st+n)].decode(); name=names.get(s.split('#')[0],s)
    if words==['*'] or any(w in name.lower() for w in words): print(f'{val:x} {name} type {info&15} size {sz}')
