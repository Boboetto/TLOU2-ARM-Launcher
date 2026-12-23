# live.py: set <absolute address> <f|i> <value> | get <address> <n words> | lod
import sys,struct,subprocess,mmap,os
sys.path.insert(0,'work/s/gm')
from gmem import G
p=int(subprocess.run(['pgrep','-f','^[^ ]*/shadps4 -g '],capture_output=True,text=True).stdout.split()[0]); g=G(p)
q=lambda a:struct.unpack('<Q',g.read(a,8))[0]; f=lambda a:struct.unpack('<f',g.read(a,4))[0]; u=lambda a:struct.unpack('<I',g.read(a,4))[0]
def put(a,b):
    old=g.read(a,len(b)); m=g.line(a); off=a-m[0]+m[2]-min(x[2] for x in g.maps if x[3]==m[3])
    w=mmap.mmap(g.o[m[3]],0x400000,mmap.MAP_SHARED,mmap.PROT_READ|mmap.PROT_WRITE,offset=0); w[off:off+len(b)]=b; w.close(); return old
if __name__=='__main__':
    c=sys.argv[1]
    if c=='set':
        a=int(sys.argv[2],16); b=struct.pack('<f',float(sys.argv[4])) if sys.argv[3]=='f' else struct.pack('<i',int(sys.argv[4],0))
        print(hex(a),'was',put(a,b).hex(),'now',g.read(a,4).hex())
    if c=='get':
        a=int(sys.argv[2],16); b=g.read(a,4*int(sys.argv[3])); print(' '.join('%.4g'%x if 1e-6<abs(x)<1e9 else str(i) for x,i in zip(struct.unpack('<%df'%(len(b)//4),b),struct.unpack('<%di'%(len(b)//4),b))))
    if c=='lod':
        fp=q(0x3b619c8); n=u(0x3407500)
        for k in range(n-4,n+1):
            r=q(fp+(k%18)*0x6c80+0x4078)
            try: print(k,hex(r),f(r+0x1a98),f(r+0x1a9c))
            except Exception as e: print(k,hex(r),e)
