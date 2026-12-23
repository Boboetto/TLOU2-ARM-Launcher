# find.py <pid> <text> [...]: guest addresses that hold a text (also in memory shared with the GPU); as a module: scan(g, bytes)
import sys,struct,os; sys.path.insert(0,"work/s")
import ctypes,mmap
from gmem import G
class W(G):
    def shared(s,m): return any(x in m[4] for x in ('dma','gem','dri','anon_inode'))
    def obj(s,m):
        if m[3] not in s.o:
            x=ctypes.CDLL(None,use_errno=True).syscall(438,s.pf,s.f[m[3]],0)
            q=mmap.mmap(x,os.lseek(x,0,2),mmap.MAP_SHARED,mmap.PROT_READ)
            start=min(int(l.split()[2],16) for l in open('/proc/self/maps') if int(l.split()[4])==m[3]); s.o[m[3]]=(q,start)
        return s.o[m[3]]
    def read(s,a,n):
        m=s.line(a)
        if m is None: raise ValueError('unmapped %x'%a)
        if not s.shared(m):
            with open('/proc/%d/mem'%s.p,'rb',buffering=0) as f: f.seek(a); return f.read(n)
        q,start=s.obj(m); o=a-m[0]+m[2]-start; return q[o:o+n]
def lines(g):
    r=[]
    for l in open('/proc/%d/maps'%g.p):
        a=l.split(None,5); lo,hi=[int(x,16) for x in a[0].split('-')]
        if lo<0x20000000000 and 'r' in a[1]: r.append((lo,hi,int(a[2],16),int(a[4]),a[5].strip() if len(a)>5 else ''))
    return r
def scan(g,texts,limit=40):
    hits=[]
    for m in lines(g):
        try:
            if g.shared(m):
                q,start=g.obj(m); b=m[2]-start; e=b+m[1]-m[0]
                for t in texts:
                    p=q.find(t,b,e)
                    while p>=0 and len(hits)<limit: hits.append((m[0]+p-b,t)); p=q.find(t,p+1,e)
            else:
                with open('/proc/%d/mem'%g.p,'rb',buffering=0) as f:
                    for a in range(m[0],m[1],1<<24):
                        try: f.seek(a); d=f.read(min((1<<24)+64,m[1]-a))
                        except OSError: continue
                        for t in texts:
                            p=d.find(t)
                            while 0<=p<(1<<24) and len(hits)<limit: hits.append((a+p,t)); p=d.find(t,p+1)
        except Exception as x: print('skipped %x: %s'%(m[0],x),file=sys.stderr)
    return hits
if __name__=='__main__':
    g=W(int(sys.argv[1]))
    for a,t in scan(g,[x.encode() for x in sys.argv[2:]]): print('%x'%a,t.decode())
