"""psarc2.py <file.psarc> [out-dir pattern]: lists an archive of your own copy, names matched by their checksum; unpacks what contains the pattern"""
import sys,struct,zlib,os,hashlib
def load(path):
    f=open(path,'rb'); h=f.read(32); toc,es,n,bs,fl=struct.unpack('>IIIII',h[12:32]); t=f.read(toc-32)
    E=[(t[i*es:i*es+16],int.from_bytes(t[i*es+16:i*es+20],'big'),int.from_bytes(t[i*es+20:i*es+25],'big'),int.from_bytes(t[i*es+25:i*es+30],'big')) for i in range(n)]
    w=2 if bs<=65536 else 3; z=t[n*es:]; Z=[int.from_bytes(z[i:i+w],'big') for i in range(0,len(z)//w*w,w)]
    def get(e,most=1<<62):
        _,b,size,off=e; f.seek(off); r=[]; have=0
        while have<min(size,most):
            c=Z[b]; d=f.read(c or min(bs,size-have)); b+=1
            if c and d[:1]==b'\x78':
                try: d=zlib.decompress(d)
                except zlib.error: pass
            r.append(d); have+=len(d)
        return b''.join(r)[:size]
    names=[x for x in get(E[0]).decode('latin1').replace('\0','\n').replace(' ','\n').split('\n') if x]
    by={}
    for k in names:
        for v in (k,k.upper(),k.lower(),k.lstrip('/'),k.lstrip('/').upper()): by[hashlib.md5(v.encode('latin1')).digest()]=k
    return [(by.get(e[0]),e) for e in E[1:]],get,names
if __name__=='__main__':
    L,get,names=load(sys.argv[1]); print(len(L),'files,',sum(k is None for k,_ in L),'without a name; in order:',sum(k==a for (k,_),a in zip(L,names)))
    for k,e in sorted(L,key=lambda x:-x[1][2]): print(e[2],k,get(e,16)[:16].hex() if len(sys.argv)<3 and e[2]>1<<20 else '')
    if len(sys.argv)>3:
        out=os.path.abspath(sys.argv[2])
        for k,e in L:
            if k and sys.argv[3] in k:
                p=os.path.normpath(os.path.join(out,k.lstrip('/')))
                if p.startswith(out+'/'): os.makedirs(os.path.dirname(p),exist_ok=True); open(p,'wb').write(get(e))
