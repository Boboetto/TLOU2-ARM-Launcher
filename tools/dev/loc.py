# loc.py <pid>: which conversion table the game's lower-case step reads (global locale of the C library)
import sys,struct; sys.path.insert(0,"work/s")
from gmem import G
import os,ctypes,mmap
class W(G):
    # GPU buffers give the right pages only when the whole object is mapped from its start
    def read(s,a,n):
        m=s.line(a)
        if m is None: raise ValueError('unmapped %x'%a)
        if 'dma' not in m[4] and 'gem' not in m[4] and 'dri' not in m[4] and 'anon_inode' not in m[4]:
            with open('/proc/%d/mem'%s.p,'rb',buffering=0) as f: f.seek(a); return f.read(n)
        if m[3] not in s.o:
            x=ctypes.CDLL(None,use_errno=True).syscall(438,s.pf,s.f[m[3]],0)
            q=mmap.mmap(x,os.lseek(x,0,2),mmap.MAP_SHARED,mmap.PROT_READ)
            # the driver adds the start of the object to the offsets in the maps: our own mapping shows it
            start=min(int(l.split()[2],16) for l in open('/proc/self/maps') if int(l.split()[4])==m[3]); s.o[m[3]]=(q,start)
        q,start=s.o[m[3]]; o=a-m[0]+m[2]-start; return q[o:o+n]
g=W(int(sys.argv[1])); q=lambda a: struct.unpack("<Q",g.read(a,8))[0]
B=0x400000; L=0x80190000
def t(n,f):
    try: print(n,f())
    except Exception as e: print(n,"error",e)
t("libc start",lambda: g.read(L+0x40160,8).hex())
t("id slot, id",lambda: (hex(q(B+0x2fa43b0)),q(q(B+0x2fa43b0)),"expected",hex(L+0x1221b8),q(L+0x1221b8)))
t("id counter",lambda: (hex(q(B+0x2fa43f0)),"expected",hex(L+0x1221b0),q(L+0x1221b0)&0xffffffff))
t("cached facet",lambda: hex(q(B+0x382b0a0)))
def facet():
    loc=q(L+0x122190); n=q(loc+0x18); arr=q(loc+0x10); i=q(L+0x1221b8); f=q(arr+8*i) if i<n else 0
    r=["locale %x facets %d ctype at %d = %x"%(loc,n,i,f)]
    if f:
        v=q(f); r+=["vtable %x (expected %x) slot4 %x"%(v,L+0x1193b0,q(v+0x20)),"tables",[hex(q(f+o)) for o in (0x10,0x18,0x20)],"expected",hex(L+0xd0c12),"t ->",g.read(q(f+0x18)+2*ord("t"),2)]
    return r
t("facet",facet)
t("import slot of the locale functions",lambda: [hex(q(B+0x2fa43b0+8*i)) for i in range(-2,3)])
