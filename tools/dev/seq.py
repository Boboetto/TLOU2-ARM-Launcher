"""seq.py <maps> <perf data> [frames]: jobs that start after the GPU interrupt, in order, until the command thread starts"""
import sys,re,runpy,io,contextlib
sys.argv=[sys.argv[0]]+sys.argv[1:3]
with contextlib.redirect_stdout(io.StringIO()): g=runpy.run_path('work/scratch/phase.py')
S,cache,nm,starts=g['S'],g['cache'],g['nm'],g['starts']
def chain(ch):
    r=[]
    for j,ip in enumerate(ch[:14]):
        k=ip if j==0 else ip-4
        if 'librx' in cache[k][0]:
            n=nm(k).replace('rx_guest::','')
            if not r or r[-1]!=n: r.append(n)
    return r
print('GPU Interrupts:'); c={}
for n,t,tm,ch in S:
    if n.startswith('GPU Int'): k=' < '.join(chain(ch)); c[k]=c.get(k,0)+1
for k,v in sorted(c.items(),key=lambda x:-x[1])[:8]: print('  ',v,k)
irq=[tm for n,t,tm,ch in S if n.startswith('GPU Int')]
for s in [x for a,x in zip(starts,starts[1:]) if x-a>30][3:5]:
    i=[x for x in irq if s-30<x<s]; print('frame start',round(s,1),'interrupts',[round(x-s,1) for x in i])
    seen=set()
    for n,t,tm,ch in sorted(S,key=lambda x:x[2]):
        if s-22<tm<s+1 and (n.startswith(('NdJob','brb','Compute','GPU Int'))):
            r=[x for x in chain(ch) if not x.startswith('rx_idle')]
            if not r: continue
            w=r.index('F_16e4620') if 'F_16e4620' in r else len(r); job=r[w-1] if w else 'loop'; k=(t,job)
            if k in seen: continue
            seen.add(k); print(f"   {tm-s:6.1f} {t[-4:]} {n[:14]} {' < '.join(r[:w][-7:])}")
