# cpser.py <name> <from ms> <len ms>: how many workers have work at a time, and what runs while only few of them do
import sys,collections,importlib.util,re
sp=importlib.util.spec_from_file_location('cpath','work/s/cpath.py'); c=importlib.util.module_from_spec(sp); sp.loader.exec_module(c)
A=c.T0; B=A+c.LN; st=0.05; n=int(c.LN/st); W=[th for th in c.run if c.tn[th].startswith('NdJob')]
awake={}; runs={}
for th in W:
    a=[0]*n; q=[0]*n; r=sorted(c.run[th])
    for i,(x,y,k,p) in enumerate(r):
        z=r[i+1][0] if p and i+1<len(r) else y
        for j in range(max(0,int((x-A)/st)),min(n,int((z-A)/st)+1)): a[j]=1
        for j in range(max(0,int((x-A)/st)),min(n,int((y-A)/st)+1)): q[j]=1
    awake[th]=a; runs[th]=q
cnt=[sum(awake[t][j] for t in W) for j in range(n)]; rc=[sum(runs[t][j] for t in W) for j in range(n)]
h=collections.Counter(cnt); print('workers with work: share of the time %',{k:round(h[k]*100/n,1) for k in sorted(h)}); h=collections.Counter(rc); print('workers on a core: share of the time %',{k:round(h[k]*100/n,1) for k in sorted(h)})
def job(s):
    for i,x in enumerate(s):
        if 'F_16e4620' in x and i: m=re.search(r'F_\w+',s[i-1]); return m[0] if m else s[i-1][:24]
    return 'loop' if any('F_16c6b80' in x for x in s) else '?'
low=collections.Counter(); allj=collections.Counter(); leaf=collections.defaultdict(collections.Counter)
for t,th,cpu,s in c.S:
    if th in awake and A<=t<B:
        j=job(s); allj[j]+=1; m=re.search(r'F_\w+',s[0]) if s else None
        if cnt[min(n-1,int((t-A)/st))]<=2: low[j]+=1; leaf[j][m[0] if m else '?']+=1
N=sum(allj.values()); L=sum(low.values()); print(N,'samples,',L,'while at most 2 workers have work')
for k,v in low.most_common(16): print('%-26s %5.1f %% of the serial part, %5.1f %% of all   %s'%(k,v*100/L,allj[k]*100/N,leaf[k].most_common(3)))
