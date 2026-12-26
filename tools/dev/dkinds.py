#!/usr/bin/env python3
"""dkinds.py <file.gpc>...: GPU cycles per frame of the game by group (kind of pass / code size of the pixel shader), one column per file."""
import re,sys
def load(f):
    blocks=[];h=None
    for l in open(f):
        r=l.rstrip('\n').split('\t')
        if r[0].startswith('=='): blocks.append({}); continue
        if r[0]=='keys': h=r[1:]; continue
        if len(r)==len(h)+1: blocks[-1][r[0]]=[float(x) for x in r[1:]]
    use=blocks[1:] or blocks; ix={n:i for i,n in enumerate(h)}
    ks={k for b in use for k in b}; mean=lambda k,c:sum(b[k][ix[c]] for b in use if k in b)/len(use)
    one=[mean(k,'n') for k in ks if '8d116368e459c3f9' in k]; sc=1/one[0] if one and one[0]>0.2 else 1
    g={}
    for k in ks:
        m=mean(k,'Mcycles')*sc; n=mean(k,'calls')*sc; fr=mean(k,'Fragments Shaded')*sc
        if k.startswith('draws'):
            t=re.search(r' (\d+x\d+ c\d)',k); s=re.search(r'\[f (\d+)',k); z=int(s[1]) if s else 0
            q=(t[1] if t else 'draws')+('' if not t or t[1][:7]!='960x540' else ' <1k px' if fr<1000 else ' >1k px')
        elif k.startswith('cs'): q='compute'
        else: q=k[:22]
        a=g.setdefault(q,[0,0]); a[0]+=m; a[1]+=n
    return g
L=[load(f) for f in sys.argv[1:]]; ks=sorted({k for g in L for k in g},key=lambda k:-max(g.get(k,[0])[0] for g in L))
print(f'{"":34s}'+''.join(f'{f.split("/")[-1][:-4]:>16s}' for f in sys.argv[1:]))
for k in ks[:22]: print(f'{k:34s}'+''.join(f'{g.get(k,[0,0])[0]:8.2f} Mc{g.get(k,[0,0])[1]:5.0f}' for g in L))
print(f'{"sum":34s}'+''.join(f'{sum(v[0] for v in g.values()):8.2f} Mc{sum(v[1] for v in g.values()):5.0f}' for g in L))
