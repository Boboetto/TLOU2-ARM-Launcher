"""texrank.py <file.psarc>...: textures of all level files in the archives of your own copy: one line each (bytes, format, mips, width, height, file, name)"""
import sys,struct,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from psarc2 import load
def cs(b,o,m=300):
    e=b.find(b'\0',o,o+m); return b[o:e if e>=0 else o+m].decode('latin1')
for path in sys.argv[1:]:
    L,get,_=load(path)
    for name,e in L:
        if not name or not name.endswith('.pak'): continue
        b=get(e,1<<16)
        if b[:4]!=b'\x79\x0a\0\0': continue
        np,pt=struct.unpack_from('<2I',b,16)
        if pt+12*np>len(b): b=get(e,pt+12*np)
        P=[struct.unpack_from('<3I',b,pt+12*i) for i in range(np)]
        if not P: continue
        b=get(e,max(o+s for o,s,_ in P))
        for off,size,_ in P:
            if off+20>len(b): continue
            n=struct.unpack_from('<H',b,off+18)[0]
            for k in range(n):
                if off+36+16*k>len(b): break
                _,item,mark=struct.unpack_from('<Q2I',b,off+20+16*k); o=off+item
                if o+140>len(b): continue
                a,ty=struct.unpack_from('<2Q',b,o)
                if ty>=size: continue
                t=cs(b,off+ty,40)
                if t!='VRAM_DESC': continue
                w=struct.unpack_from('<20I',b,o+48)
                print(w[4],hex(w[10]),w[12],w[13],w[14],w[15],w[8],os.path.basename(path)+':'+name,(cs(b,off+w[18]) if w[18]<size else '?').replace('[BUILD_INTERMEDIATE]',''),sep='\t')
