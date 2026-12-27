#!/usr/bin/env python3
"""smalld.py <file.gpc>...: what the draws of the forward-lit pass cost by the number of fragments a draw shades and by the code size of the pixel shader (GPC_MODE=draws)"""
import re,sys
for fn in sys.argv[1:]:
    blocks=[];h=None
    for l in open(fn):
        r=l.rstrip('\n').split('\t')
        if r[0].startswith('=='): blocks.append({}); continue
        if r[0]=='keys': h=r[1:]; continue
        if h and len(r)==len(h)+1: blocks[-1][r[0]]=[float(x) for x in r[1:]]
    use=blocks[1:] or blocks; ix={n:i for i,n in enumerate(h)}
    ks={k for b in use for k in b}; mean=lambda k,c:sum(b[k][ix[c]] for b in use if k in b)/len(use)
    one=[mean(k,'n') for k in ks if '8d116368e459c3f9' in k]; sc=1/one[0] if one and one[0]>0.2 else 1
    t={}; tot=0
    for k in ks:
        if not k.startswith('draws 960x540 c2'): continue
        m=mean(k,'Mcycles')*sc; n=mean(k,'calls')*sc; f=mean(k,'Fragments Shaded')*sc
        if n<=0: continue
        z=int(re.search(r'\[f (\d+)',k)[1]); p=f/n
        a=next(i for i,x in enumerate((20,60,150,400,1000,4000,1e12)) if p<x); b=next(i for i,x in enumerate((4096,8192,16384,24576,1e9)) if z<x)
        e=t.setdefault((a,b),[0,0,0]); e[0]+=m; e[1]+=n; e[2]+=f; tot+=m
    print(fn,'forward-lit %.2f Mcycles'%tot); print('fragments a draw | code < 4K        < 8K        < 16K       < 24K       more')
    for a,x in enumerate(('< 20','< 60','< 150','< 400','< 1000','< 4000','more')):
        print('%16s |'%x+' '.join('%6.2f %4.0f'%tuple(t.get((a,b),[0,0])[:2]) for b in range(5))+'   sum %.2f'%sum(t.get((a,b),[0])[0] for b in range(5)))
