"""pldiff.py <folder> <bad frame> [good frames...]: pass log without addresses: how often each program ran, targets by kind, clears; with the engine's shader names"""
import sys,re,os,collections
D,n=sys.argv[1],int(sys.argv[2]); G=[int(x) for x in sys.argv[3:]] or [n-1,n+1]
N={}
p='work/s/shnames.txt'
if os.path.exists(p): N=dict(l.split(' ',1) for l in open(p))
def load(k):
    c=collections.Counter(); last=[]
    for l in open(f'{D}/{k:06}.txt'):
        w=l.split()
        if not w: continue
        if w[0]=='stage': last.append(w[1]); continue
        if w[0] in('dispatch','draw'):
            t=' '.join(re.sub(r'[0-9a-f]+:','',x,count=1) for x in w[1:] if x[0]=='T' and ':' in x)
            c[(w[0],' '.join(last),t)]+=1; last=[]
        elif w[0] in ('clear','upload','new','replaced','pixels'):
            c[(w[0],re.sub(r'\b[0-9a-f]{8,}\b','~',l.strip()) if w[0]!='pixels' else w[-1],'')]+=1
    return c
B=load(n); C=[load(g) for g in G]
print('bad',n,'good',G)
for k in sorted(set(B).union(*C),key=str):
    v=[c[k] for c in C]
    if B[k]<min(v) or B[k]>max(v):
        nm=' '.join(N.get(h,'').strip()[:50] for h in k[1].split() if h in N)
        print(f'{B[k]:4} against {v}  {k[0]} {k[1][:110]} {nm} {k[2][:80]}')
