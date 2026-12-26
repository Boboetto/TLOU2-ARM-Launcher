#!/usr/bin/env python3
"""gapview.py <file of the gap layer>: per window: GPU at work for the game, standing still because nothing was queued, and still although the next submission was there"""
import sys
W=[]
for l in open(sys.argv[1]):
    r=l.split()
    if l.startswith('=='): W.append(([],[]))
    elif r[0]=='s': W[-1][0].append([float(x) for x in r[1:5]]+[int(r[5]),int(r[6])])
    elif r[0]=='p': W[-1][1].append([float(x) for x in r[1:]])
for S,P in W:
    S=S[20:]; span=S[-1][3]-S[0][2]; work=sum(s[3]-s[2] for s in S); starve=late=0; L=[]; big=[]; un=[]
    for a,b in zip(S,S[1:]):
        g=b[2]-a[3]
        if g<0: continue
        hungry=max(0,min(g,b[1]-a[3])); starve+=hungry; r=g-hungry; late+=r; (un if hungry else L).append(r)
        if g>0.8: big.append((round(a[3]-S[0][2],1),round(g,2),round(hungry,2)))
    fr=sum(S[0][2]<p[0]<S[-1][3] for p in P) or 1
    q=sorted(L); med=lambda v:v[len(v)//2] if v else 0
    print(f'{span:.0f} ms, {fr} presents, {len(S)} submissions: work {100*work/span:.1f} %, nothing queued {100*starve/span:.1f} %, queued but not begun {100*late/span:.1f} %')
    print(f'   per present: {span/fr:.1f} ms = work {work/fr:.1f} + nothing queued {starve/fr:.1f} + not begun {late/fr:.1f}')
    print(f'   not begun: {len(L)} times with a full queue, median {med(q):.3f} ms, 90 % {q[int(len(q)*.9)] if q else 0:.3f}, sum {sum(L)/fr:.2f} ms per present; {len(un)} times after an empty queue, median {med(sorted(un)):.3f}, sum {sum(un)/fr:.2f}')
    h=[0]*8
    for x in L: h[min(7,int(x/0.1))]+=x
    print('   ms by length of the pause (0.1 ms steps):',[round(x/fr,2) for x in h],' submit call takes %.3f ms, with a wait: %d'%(sum(s[1]-s[0] for s in S)/len(S),sum(s[5]>0 for s in S)))
    print('   longest:',sorted(big,key=lambda x:-x[1])[:8])
