#!/usr/bin/env python3
"""drawcmp.py <a.gpc> <b.gpc> [text] [rows]: the same kinds of draws in two runs: kilocycles per draw, instructions, texture reads, sorted by the cost in a."""
import re,sys
def load(f):
    blocks=[];h=None
    for l in open(f):
        r=l.rstrip('\n').split('\t')
        if r[0].startswith('=='): blocks.append({}); continue
        if r[0]=='keys': h=r[1:]; continue
        if len(r)==len(h)+1: blocks[-1][r[0]]=[float(x) for x in r[1:]]
    use=blocks[1:] or blocks; ix={n:i for i,n in enumerate(h)}; o={}
    for k in {k for b in use for k in b}:
        v=[b[k] for b in use if k in b]; w=[x[ix['Mcycles']] for x in v]; t=sum(w) or 1e-9; c=sum(x[ix['calls']] for x in v) or 1e-9
        rel=lambda n:sum(x[ix[n]]*y for x,y in zip(v,w))/t
        o[re.sub(r' \[f.*','',k)]=(t/c*1e3,sum(x[ix['Fragments Shaded']] for x in v)/c,sum(x[ix['Fragment Instructions']] for x in v)/c/1e3,rel('Textures / Fragment'),rel('% Shaders Busy'),rel('% Time ALUs Working'),rel('% Time Shading Fragments'),c/len(use)*2)
    return o
A,B=load(sys.argv[1]),load(sys.argv[2]); t=sys.argv[3] if len(sys.argv)>3 else ' c2 '; n=int(sys.argv[4]) if len(sys.argv)>4 else 40
print('kcyc a -> b | frags a b | kinstr a b | tex/f a b | busy a b | alu a b | fs% | draws')
for k in sorted((k for k in A if k in B and t in k),key=lambda k:-A[k][0]*A[k][7])[:n]:
    a,b=A[k],B[k]; print(f'{a[0]:5.0f} ->{b[0]:5.0f} |{a[1]:6.0f}{b[1]:6.0f} |{a[2]:7.0f}{b[2]:7.0f} |{a[3]:5.0f}{b[3]:5.0f} |{a[4]:3.0f}{b[4]:3.0f} |{a[5]:3.0f}{b[5]:3.0f} |{b[6]:3.0f} |{a[7]:3.0f} {k[34:80]}')
