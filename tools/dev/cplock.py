# cplock.py <name> <function>: who waits at the spin lock in this function and who holds it, over time
import sys,collections,importlib.util,re
fn=sys.argv[2]; sys.argv=[sys.argv[0],sys.argv[1],'145','450']
sp=importlib.util.spec_from_file_location('cpath','work/s/cpath.py'); c=importlib.util.module_from_spec(sp); sp.loader.exec_module(c)
W=collections.defaultdict(list); H=collections.defaultdict(list)
for t,th,cpu,s in c.S:
    if c.T0<=t<c.T0+c.LN and any(fn in x for x in s):
        (W if 'pause' in s[0] else H)[th].append((t,cpu,' < '.join(re.search(r'F_\w+',x)[0] if 'F_' in x else x[:18] for x in s[:4])))
ep=[]
for th,l in W.items():
    a=l[0][0]; b=a; n=1
    for (t,cpu,_) in l[1:]+[(1e9,0,'')]:
        if t-b>1.6: ep.append((a,b,n,th)); a=t; n=0
        b=t; n+=1
ep.sort(); print(len(ep),'waits, %d samples waiting, %d samples inside'%(sum(e[2] for e in ep),sum(len(v) for v in H.values())))
import statistics
d=[b-a for a,b,n,_ in ep]; print('longest waits ms',[round(x,1) for x in sorted(d,reverse=True)[:12]])
A=max(ep,key=lambda e:e[1]-e[0]); a0,b0=A[0],A[1]; print('around the longest: %.1f-%.1f'%(a0,b0))
for a,b,n,th in ep:
    if a<b0+3 and b>a0-3: print('  waits %d %.1f-%.1f (%d)'%(th,a,b,n))
for th,l in H.items():
    for t,cpu,s in l:
        if a0-3<t<b0+3: print('  inside %d %.2f cpu%d %s'%(th,t,cpu,s))
for th,r in c.run.items():
    if c.tn[th].startswith('NdJob'):
        x=[(round(a,1),round(b,1),k,'P' if p else 's') for a,b,k,p in sorted(r) if b>a0-1 and a<b0+1]; print('  runs',th,x[:14])
