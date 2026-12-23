#!/usr/bin/env python3
"""gpcview.py <file.gpc> [rows] [skip]: the GPU's own counters per pass and shader, dearest first (mean of all blocks but the first <skip>)."""
import sys,re
f=sys.argv[1]; rows=int(sys.argv[2]) if len(sys.argv)>2 else 40; skip=int(sys.argv[3]) if len(sys.argv)>3 else 1
blocks=[];h=None
for l in open(f):
    r=l.rstrip('\n').split('\t')
    if r[0].startswith('=='): blocks.append({}); print(r[0]) if '-v' in sys.argv else None; continue
    if r[0]=='keys': h=r; continue
    if len(r)==len(h): blocks[-1][r[0]]=[float(x) for x in r[1:]]
use=blocks[skip:] or blocks; names=h[1:]; ix={n:i for i,n in enumerate(names)}; M=ix['Mcycles']
keys={k for b in use for k in b}; out=[]
for k in keys:
    v=[b[k] for b in use if k in b]; w=[x[M] for x in v]; tot=sum(w) or 1e-9; m=[]
    for i,n in enumerate(names):
        rel='%' in n or 'Avg' in n or 'Average' in n or ' / ' in n
        m.append(sum(x[i]*y for x,y in zip(v,w))/tot if rel else sum(x[i] for x in v)/len(use))
    out.append((k,m))
one=[m[ix['n']] for k,m in out if '8d116368e459c3f9' in k]
if one and one[0]>0.2:  # this shader runs once per frame of the game; the screen is shown more often than that
    for _,m in out:
        for i,n in enumerate(names):
            if not('%' in n or 'Avg' in n or 'Average' in n or ' / ' in n): m[i]/=one[0]
    print(f'scaled by 1/{one[0]:.3f} to frames of the game')
out.sort(key=lambda t:-t[1][M]); g=lambda m,n:m[ix[n]]
print(f'{len(use)} blocks used; sum {sum(m[M] for _,m in out):.1f} Mcycles in {len(out)} kinds')
print(f'{"what":50s}{"Mcyc":>6s}{"n":>6s}{"calls":>6s}{"groups/v":>9s}|{"busy":>5s}{"alu":>5s}{"stal":>5s}{"tex":>5s}{"txst":>5s}{"mem":>5s}|{"VS%":>4s}{"FS%":>4s}|{"kfrag":>7s}{"alu/f":>6s}{"kvert":>7s}{"alu/v":>6s}{"kprim":>7s}{"lrz%":>5s}|{"rdMB":>6s}{"wrMB":>6s}')
for k,m in out[:rows]:
    k=re.sub(r'(Compute|Graphics) Pipeline ','',k)
    print(f'{k[:50]:50s}{m[M]:6.2f}{g(m,"n"):6.0f}{g(m,"calls"):6.0f}{g(m,"groups"):9.0f}|{g(m,"% Shaders Busy"):5.0f}{g(m,"% Time ALUs Working"):5.0f}{g(m,"% Shaders Stalled"):5.0f}{g(m,"% Texture Pipes Busy"):5.0f}{g(m,"% Texture Fetch Stall"):5.0f}{g(m,"% Stalled on System Memory"):5.0f}|{g(m,"% Time Shading Vertices"):4.0f}{g(m,"% Time Shading Fragments"):4.0f}|{g(m,"Fragments Shaded")/1e3:7.0f}{g(m,"ALU / Fragment"):6.0f}{g(m,"Vertices Shaded")/1e3:7.0f}{g(m,"ALU / Vertex"):6.0f}{g(m,"Pre-clipped Polygon")/1e3:7.0f}{g(m,"% LRZ Pixel Killed"):5.0f}|{g(m,"Read Total (Bytes)" if "Read Total (Bytes)" in ix else "Texture Memory Read BW (Bytes)")/1e6:6.1f}{g(m,"Write Total (Bytes)")/1e6 if "Write Total (Bytes)" in ix else 0:6.1f}')
