"""plval.py <folder> <bad> <good...>: words and small memory that the CS_/PS_ light programs read, per program and call: words that differ in the bad frame from all good ones while those agree"""
import sys,struct,re
D=sys.argv[1]; fr=[int(x) for x in sys.argv[2:]]
N=dict(l.strip().split(' ',1) for l in open('work/s/shnames.txt'))
def load(n):
    b=open(f'{D}/{n:06}.bin','rb').read(); W=struct.unpack(f'<{len(b)//4}I',b)
    o={};cnt={};cur=None;reads=0;pend=[]
    for l in open(f'{D}/{n:06}.txt'):
        w=l.split()
        if not w: continue
        m=re.search(r'(?:words|memory) (\d+) at (\d+)',l)
        if w[0]=='stage':
            cur=w[1];cnt[cur]=cnt.get(cur,0)+1;reads=0
            o[(cur,cnt[cur],'words')]=W[int(m[2]):int(m[2])+int(m[1])]
        elif w[0]=='reads' and cur:
            reads+=1;o[(cur,cnt[cur],f'mem{reads}')]=W[int(m[2]):int(m[2])+int(m[1])]
    return o,cnt
def f(x):
    v=struct.unpack('<f',struct.pack('<I',x))[0]
    return f'{v:.4g}' if 1e-5<abs(v)<1e7 else hex(x)
L=[load(n) for n in fr]; B,bc=L[0]
G=[x[0] for x in L[1:]]
for k,v in B.items():
    if any(k not in g for g in G) : continue
    if any(len(g[k])!=len(v) for g in G):
        print(N.get(k[0],k[0]),k[1:],'length',len(v),[len(g[k]) for g in G]); continue
    d=[i for i in range(len(v)) if all(g[k][i]==G[0][k][i] for g in G) and v[i]!=G[0][k][i]]
    if d: print(N.get(k[0],k[0]),k[1:],len(d),'of',len(v),' '.join(f'[{i}] {f(v[i])} for {f(G[0][k][i])}' for i in d[:7]))
