"""psarc.py <file.psarc> [out-dir]: lists a PSARC archive of your own copy (and unpacks it)."""
import sys,struct,zlib,os
f=open(sys.argv[1],'rb'); h=f.read(32); toc,es,n,bs,fl=struct.unpack('>IIIII',h[12:32]); t=f.read(toc-32)
E=[(int.from_bytes(t[i*es+16:i*es+20],'big'),int.from_bytes(t[i*es+20:i*es+25],'big'),int.from_bytes(t[i*es+25:i*es+30],'big')) for i in range(n)]
w=2 if bs<=65536 else 3; z=t[n*es:]; Z=[int.from_bytes(z[i:i+w],'big') for i in range(0,len(z)//w*w,w)]
def get(e):
    b,size,off=e; f.seek(off); r=b''
    while len(r)<size:
        c=Z[b]; d=f.read(c or bs); b+=1
        if c and d[:1]==b'\x78':
            try: d=zlib.decompress(d)
            except zlib.error: pass
        r+=d
    return r[:size]
names=get(E[0]).decode('latin1').replace('\0','\n').replace(' ','\n').split('\n')
print('flags',fl,'files',n-1,'bytes',sum(e[1] for e in E[1:]))
for k,e in zip(names,E[1:]):
    print(e[1],k)
    if len(sys.argv)>2:
        p=os.path.normpath(os.path.join(sys.argv[2],k.lstrip('/')))
        if not p.startswith(os.path.abspath(sys.argv[2])+'/'): continue
        os.makedirs(os.path.dirname(p),exist_ok=True); open(p,'wb').write(get(e))
