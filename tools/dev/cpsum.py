# cpsum.py <name> <from ms> <len ms>: per thread: runs, waits in line after being pushed off, sleeps; who pushed the workers off; how many cores idle meanwhile
import sys,collections,importlib.util
sp=importlib.util.spec_from_file_location('cpath','work/s/cpath.py'); c=importlib.util.module_from_spec(sp); sp.loader.exec_module(c)
A=c.T0; B=A+c.LN; R=collections.defaultdict(lambda:[0,0,0]); cpu=collections.defaultdict(list); lines=[]
for th,r in c.run.items():
    r.sort()
    for i,(a,b,k,p) in enumerate(r):
        b=min(b,1e6); o=min(b,B)-max(a,A)
        if o>0: R[th][0]+=o; cpu[k].append((max(a,A),min(b,B),th))
        if p and i+1<len(r):
            o=min(r[i+1][0],B)-max(b,A)
            if o>0: R[th][1]+=o; R[th][2]+=1; lines.append((max(b,A),min(r[i+1][0],B),th,k,r[i+1][2]))
print('cores busy with the game %:',{k:round(sum(y-x for x,y,_ in v)/c.LN*100) for k,v in sorted(cpu.items())})
for th,(a,b,n) in sorted(R.items(),key=lambda x:-x[1][0])[:22]: print('%-16s %6d runs %5.1f %%  in line %5.1f %%  %4d times'%(c.tn[th],th,a/c.LN*100,b/c.LN*100,n))
# who runs on the core during a worker's wait in line
who=collections.Counter(); idle=collections.Counter(); tot=0
for v in cpu.values(): v.sort()
import bisect
for x,y,th,k,k2 in lines:
    if not c.tn[th].startswith('NdJob'): continue
    tot+=y-x
    for a,b,t in cpu[k]:
        if b>x and a<y and t!=th: who[c.tn[t].split(':')[-1][:12]]+=min(b,y)-max(a,x)
    m=(x+y)/2; idle[sum(1 for q in range(8) if not any(a<=m<b for a,b,_ in cpu[q]))]+=y-x
print('workers in line %.1f ms; meanwhile on their core: %s'%(tot,[(k,round(v,1)) for k,v in who.most_common(12)]))
print('cores without the game meanwhile (share of that time):',{k:round(v/tot*100) for k,v in sorted(idle.items())})
