import sys,struct,collections,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from psarc2 import load
class Pak:
    def __init__(s,b):
        s.b=b; s.li,s.lo,s.np,pt,s.nf,ft=struct.unpack_from('<6I',b,8); s.P=[struct.unpack_from('<3I',b,pt+12*i) for i in range(s.np)]
        d,n,m=struct.unpack_from('<3I',b,ft+4)[0],struct.unpack_from('<I',b,ft+8)[0],0
        s.fix={}; end=s.P[0][0]
        for o in range(d,end-7,8):
            a,c,off=struct.unpack_from('<2HI',b,o)
            if a<s.np and c<s.np: s.fix[(a,off)]=c
    def ptr(s,page,off):
        t=s.fix.get((page,off)); 
        return None if t is None else (t,struct.unpack_from('<Q',s.b,s.P[page][0]+off)[0])
    def u(s,page,off,f): return struct.unpack_from('<'+f,s.b,s.P[page][0]+off)
    def cs(s,page,off,m=200):
        o=s.P[page][0]+off; e=s.b.find(b'\0',o,o+m); return s.b[o:e if e>=0 else o+m].decode('latin1')
    def items(s):
        for i,(off,size,_) in enumerate(s.P):
            for k in range(struct.unpack_from('<H',s.b,off+18)[0]):
                item=s.u(i,20+16*k+8,'I')[0]; t=s.u(i,item+8,'Q')[0]
                if t<size: yield i,item,s.cs(i,t,40)
if __name__=='__main__':
    L,get,_=load(sys.argv[1]); e=dict(L)[sys.argv[2]]; p=Pak(get(e)); print(len(p.fix),'pointers')
    for i,item,t in p.items():
        if t!='GEOMETRY_1': continue
        o=item+48; w=p.u(i,o,'44I'); print(w)
        for q in range(8,44,2):
            r=p.ptr(i,o+4*q)
            if r:
                print('+%d ->'%q,r[0],hex(r[1])); 
                for z in range(0,2): print('     ',' '.join('%x'%x for x in p.u(*r,'%dI'%48)) if z==0 else [ (k,p.cs(*p.ptr(r[0],r[1]+4*k),60)) for k in range(0,48,2) if p.ptr(r[0],r[1]+4*k)][:6])
