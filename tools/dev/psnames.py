"""psnames.py <file.psarc>: shaders of a PSARC archive with their right names: "hash name". The entries stand in the order of the MD5 of their name, not in that of the list."""
import sys,struct,zlib,hashlib,collections
f=open(sys.argv[1],'rb'); h=f.read(32); toc,es,n,bs,fl=struct.unpack('>IIIII',h[12:32]); t=f.read(toc-32)
E={t[i*es:i*es+16]:(int.from_bytes(t[i*es+16:i*es+20],'big'),int.from_bytes(t[i*es+20:i*es+25],'big'),int.from_bytes(t[i*es+25:i*es+30],'big')) for i in range(n)}
first=t[:16]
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
names=[x for x in get(E[first]).decode('latin1').replace('\0','\n').split('\n') if x]
hit=0; A=collections.defaultdict(list)
for k in names:
    e=next((E[m] for v in (k,k.upper(),k.lower(),k.lstrip('/'),k.lstrip('/').upper(),'/'+k,('/'+k).upper()) for m in [hashlib.md5(v.encode('latin1')).digest()] if m in E),None)
    if not e: continue
    hit+=1; b=get(e); i=b.find(b'OrbShdr')
    if i>=0: A[struct.unpack('<Q',b[i+16:i+24])[0]].append(k.rsplit('/')[-1].rsplit('.')[0])
print(len(names),'names,',hit,'found by MD5',file=sys.stderr)
for h in sorted(A): print(f'{h:#x}',','.join(sorted(A[h]))[:200])
