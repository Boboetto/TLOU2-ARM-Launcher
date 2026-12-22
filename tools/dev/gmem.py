"""gmem.py: G(pid).read(addr,size): reads guest memory of a running game through its dma-buf descriptors"""
import os,ctypes,mmap,re
L=ctypes.CDLL(None,use_errno=True)
class G:
    def __init__(s,p):
        s.p=p; s.pf=os.pidfd_open(p); s.f={}; s.maps=[]
        for l in open(f'/proc/{p}/maps'):
            a=l.split(None,5); lo,hi=[int(x,16) for x in a[0].split('-')]; s.maps.append((lo,hi,int(a[2],16),int(a[4]),a[5].strip() if len(a)>5 else ''))
        for fd in os.listdir(f'/proc/{p}/fd'):
            try: st=os.stat(f'/proc/{p}/fd/{fd}'); s.f.setdefault(st.st_ino,int(fd))
            except OSError: pass
        s.o={}
    def line(s,a): return next((m for m in s.maps if m[0]<=a<m[1]),None)
    def read(s,a,n):
        m=s.line(a)
        if m is None: raise ValueError('unmapped')
        if 'dma' not in m[4] and 'udma' not in m[4]:
            with open(f'/proc/{s.p}/mem','rb',buffering=0) as f: f.seek(a); return f.read(n)
        if m[3] not in s.o:
            x=L.syscall(438,s.pf,s.f[m[3]],0)
            if x<0: raise OSError(ctypes.get_errno(),'pidfd_getfd')
            s.o[m[3]]=x
        off=a-m[0]+m[2]; pg=off&~0xffff
        q=mmap.mmap(s.o[m[3]],0x20000,mmap.MAP_SHARED,mmap.PROT_READ,offset=pg); b=q[off-pg:off-pg+n]; q.close(); return b
