# lod.py <run log>: cycles per frame at each scale of background detail, against the seconds at 1 just before and after
import re,sys
from statistics import mean,median
seg=[]
for l in open(sys.argv[1],errors="replace"):
    l=re.sub(r"\x1b\[[0-9;]*m","",l)
    m=re.search(r"\[lod\] scale ([0-9.]+)",l)
    if m: seg.append((float(m[1]),[])); continue
    if "[stats]" in l and seg:
        c=re.search(r"([0-9.]+) Mcycles",l) or re.search(r"([0-9.]+) ?Mc",l); f=re.search(r"([0-9.]+) fps",l); d=re.search(r"colour ([0-9]+)k depth",l)
        if c and f: seg[-1][1].append((float(c[1]),float(f[1]),int(d[1]) if d else 0))
seg=[(s,v[2:]) for s,v in seg]
res={}
for i in range(1,len(seg)-1):
    s,v=seg[i]
    if s==1 or not v or not seg[i-1][1] or not seg[i+1][1] or seg[i-1][0]!=1 or seg[i+1][0]!=1: continue
    a=lambda k,x: mean(t[k] for t in x)
    base=[(a(k,seg[i-1][1])+a(k,seg[i+1][1]))/2 for k in range(3)]; now=[a(k,v) for k in range(3)]
    res.setdefault(s,[]).append((base,now))
for s,r in sorted(res.items()):
    print(f"x{s}: {len(r)} rounds; Mcycles {mean(b[0] for b,n in r):.1f} > {mean(n[0] for b,n in r):.1f} (median saved {median(b[0]-n[0] for b,n in r):+.2f}); fps {mean(b[1] for b,n in r):.2f} > {mean(n[1] for b,n in r):.2f}; thousand depth vertices {mean(b[2] for b,n in r):.0f} > {mean(n[2] for b,n in r):.0f}; each round {' '.join(f'{b[0]-n[0]:+.1f}' for b,n in r)}")
