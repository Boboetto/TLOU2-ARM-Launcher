"""geomrank.py <file.psarc>...: the parts of all models in the level and character files of your own copy: triangles, vertices, streams, file, name"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from psarc2 import load; from pakgeo import Pak
import struct
for path in sys.argv[1:]:
    L,get,_=load(path)
    for name,e in L:
        if not name or not name.endswith('.pak') or 'texturedict' in name or e[2]<1000: continue
        b=get(e,1<<16)
        if b[:4]!=b'\x79\x0a\0\0': continue
        np,pt=struct.unpack_from('<2I',b,16)
        if np>5000: continue
        if pt+12*np>len(b): b=get(e,pt+12*np)
        b=get(e,max(sum(struct.unpack_from('<2I',b,pt+12*i)) for i in range(np)) if np else 64)
        if b'GEOMETRY_1' not in b: continue
        try:
            p=Pak(b)
            for i,item,t in p.items():
                if t!='GEOMETRY_1': continue
                n=p.u(i,item+48+8,'I')[0]; at=p.ptr(i,item+48+40)
                if not at: continue
                for k in range(n):
                    o=at[1]+176*k; v=p.u(at[0],o,'44I'); nm=p.ptr(at[0],o+32)
                    print(v[33]//3,v[32],v[34],os.path.basename(path)+':'+name,p.cs(*nm,300).replace('pmCollection0.','') if nm else '?',sep='\t')
        except Exception as x: print('failed',name,x,file=sys.stderr)
