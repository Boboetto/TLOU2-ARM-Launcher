"""plstate.py <folder> <A frames,> <B frames,>: words, sizes and dispatch counts that are one thing in all A frames and another in all B frames"""
import sys,struct,re,collections
D=sys.argv[1];A=[int(x) for x in sys.argv[2].split(',')];B=[int(x) for x in sys.argv[3].split(',')]
N=dict(l.strip().split(' ',1) for l in open('work/s/shnames.txt'))
def load(n):
    b=open(f'{D}/{n:06}.bin','rb').read(); W=struct.unpack(f'<{len(b)//4}I',b); o={};cnt=collections.Counter();cur=None;r=0
    for l in open(f'{D}/{n:06}.txt'):
        w=l.split()
        if not w: continue
        if w[0]=='stage':
            cur=w[1];cnt[cur]+=1;r=0;o[(cur,cnt[cur],'words')]=W[int(w[5]):int(w[5])+int(w[3])]
        elif w[0]=='reads' and cur:
            r+=1;o[(cur,cnt[cur],f'mem{r}')]=W[int(w[5]):int(w[5])+int(w[3])]
    return o,cnt
LA=[load(n) for n in A];LB=[load(n) for n in B]
f=lambda x:(lambda y:f'{y:.4g}' if 1e-5<abs(y)<1e7 else hex(x))(struct.unpack('<f',struct.pack('<I',x))[0])
print('-- counts')
for h in sorted(set().union(*[set(c) for _,c in LA+LB])):
    a=[c[h] for _,c in LA];b=[c[h] for _,c in LB]
    if max(a)<min(b) or max(b)<min(a): print(N.get(h,h)[:60],a,b)
print('-- values')
for k in LA[0][0]:
    if not all(k in o for o,_ in LA+LB): continue
    vs=[o[k] for o,_ in LA+LB]; m=min(map(len,vs)); na=len(LA)
    if len(set(map(len,vs[:na])))==1 and len(set(map(len,vs[na:])))==1 and len(vs[0])!=len(vs[-1]): print(N.get(k[0],k[0])[:50],k[1:],'length',len(vs[0]),len(vs[-1]))
    d=[i for i in range(m) if vs[0][i]!=vs[-1][i] and all(v[i]==vs[0][i] for v in vs[:na]) and all(v[i]==vs[-1][i] for v in vs[na:])]
    if d: print(N.get(k[0],k[0])[:50],k[1:],len(d),'of',m,' '.join(f'[{i}] {f(vs[0][i])}|{f(vs[-1][i])}' for i in d[:9]))
