# cppre.py <name> <from ms> <len ms>: who pushes the workers off their core, how often and for how long
import sys,collections,importlib.util,bisect
sp=importlib.util.spec_from_file_location('cpath','work/s/cpath.py'); c=importlib.util.module_from_spec(sp); sp.loader.exec_module(c)
A=c.T0; B=A+c.LN; cpu=collections.defaultdict(list)
for th,r in c.run.items():
    for a,b,k,p in r: cpu[k].append((a,b,th,p))
for v in cpu.values(): v.sort()
N=collections.Counter(); L=collections.Counter(); W=collections.Counter()
for th,r in c.run.items():
    if not c.tn[th].startswith('NdJob'): continue
    r.sort()
    for i,(a,b,k,p) in enumerate(r[:-1]):
        if not p or not A<=b<B: continue
        v=cpu[k]; j=bisect.bisect_left(v,(b-0.001,)); nx=v[j] if j<len(v) and v[j][0]<b+0.06 else None
        n=c.tn[nx[2]].split(':')[-1][:14] if nx else 'others'
        w=r[i+1][0]-b; N[n]+=1; W[n]+=w; L[n]+=(nx[1]-nx[0]) if nx else 0
print('per 100 ms: pushed off by | times | then in line ms | that one ran ms')
f=100/c.LN
for k,n in sorted(W.items(),key=lambda x:-x[1])[:18]: print('%-16s %6.1f %7.1f %7.1f'%(k,N[k]*f,n*f,L[k]*f))
