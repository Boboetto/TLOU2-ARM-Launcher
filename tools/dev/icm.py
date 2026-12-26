#!/usr/bin/env python3
"""icm.py <file.gpc> [filter]: instruction cache misses per kind of draw: cycles by miss rate, then the dearest kinds."""
import sys
blocks=[];h=None
for l in open(sys.argv[1]):
    r=l.rstrip('\n').split('\t')
    if r[0].startswith('=='): blocks.append({}); continue
    if r[0]=='keys': h=r[1:]; continue
    if len(r)==len(h)+1: blocks[-1][r[0]]=[float(x) for x in r[1:]]
flt=sys.argv[2] if len(sys.argv)>2 else ''
use=blocks[1:] or blocks; ix={n:i for i,n in enumerate(h)}
cols=['Mcycles','calls','% Instruction Cache Miss','% Shaders Busy','% Shaders Stalled','% Texture Fetch Stall','% Time ALUs Working','Fragments Shaded','ALU / Fragment','Fragment Instructions','% Stalled on System Memory']
out=[]
for k in {k for b in use for k in b}:
    if flt not in k: continue
    v=[b[k] for b in use if k in b]; w=[x[0+ix['Mcycles']] for x in v]; t=sum(w) or 1e-9
    m=[sum(x[ix[c]]*y for x,y in zip(v,w))/t if '%' in c or '/' in c else sum(x[ix[c]] for x in v)/len(use) for c in cols]
    out.append((k,m))
out.sort(key=lambda t:-t[1][0]); tot=sum(m[0] for _,m in out)
print(f'{len(out)} kinds, {tot:.2f} Mcycles')
for a,b in ((0,2),(2,5),(5,10),(10,20),(20,40),(40,101)):
    s=[m for _,m in out if a<=m[2]<b]; print(f'  miss {a:3d}-{b:3d} %: {len(s):4d} kinds {sum(m[1] for m in s):6.0f} draws {sum(m[0] for m in s):6.2f} Mc')
print('Mcyc calls miss% busy% stal% txst% alu% frags alu/f instr mem%')
for k,m in out[:int(sys.argv[3]) if len(sys.argv)>3 else 25]: print(f'{m[0]:5.2f}{m[1]:5.0f}{m[2]:6.1f}{m[3]:5.0f}{m[4]:5.0f}{m[5]:5.0f}{m[6]:5.0f}{m[7]:8.0f}{m[8]:7.0f}{m[9]:10.0f}{m[10]:5.0f}  {k[:110]}')
