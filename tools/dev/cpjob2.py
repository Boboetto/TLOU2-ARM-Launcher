# cpjob2.py <name> <from ms> <len ms>: the game's jobs by share, each with its leaf functions
import sys,collections,importlib.util,re
sp=importlib.util.spec_from_file_location('cpath','work/s/cpath.py'); c=importlib.util.module_from_spec(sp); sp.loader.exec_module(c)
A=c.T0; B=A+c.LN; al=collections.Counter(); lf=collections.defaultdict(collections.Counter); ch=collections.defaultdict(collections.Counter)
def nm(x): m=re.search(r'F_\w+',x); return m[0] if m else x[:22]
for t,th,cpu,s in c.S:
    if c.tn[th].startswith('NdJob') and A<=t<B and s:
        j='loop'
        for i,x in enumerate(s):
            if 'F_16e4620' in x and i: j=nm(s[i-1]); break
        al[j]+=1; lf[j][nm(s[0])]+=1
        if i>=2: ch[j][nm(s[i-2])]+=1
N=sum(al.values()); print(N)
for j,v in al.most_common(16): print('%-14s %5.1f %%  leaves %s | called %s'%(j[:14],v*100/N,' '.join('%s:%d'%(a,b*100/v) for a,b in lf[j].most_common(6)),' '.join('%s:%d'%(a,b*100/v) for a,b in ch[j].most_common(4))))
