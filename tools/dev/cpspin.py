# cpspin.py <name>: time of the workers in waiting loops, and who waits
import sys,collections,importlib.util,re
sys.argv=[sys.argv[0],sys.argv[1],'145','450']
sp=importlib.util.spec_from_file_location('cpath','work/s/cpath.py'); c=importlib.util.module_from_spec(sp); sp.loader.exec_module(c)
def nm(x): m=re.search(r'F_\w+',x); return m[0] if m else x[:30]
N=0; L=collections.Counter(); P=collections.Counter()
for t,th,cpu,s in c.S:
    if c.tn[th].startswith('NdJob') and s and c.T0<=t<c.T0+c.LN:
        N+=1; l=nm(s[0]); L[l]+=1
        if 'pause' in l or 'idle_wait' in l: P[l[:14]+' < '+' < '.join(nm(x) for x in s[1:6])]+=1
print(N); print(' '.join('%s:%.1f'%(k,v*100/N) for k,v in L.most_common(40)))
for k,v in P.most_common(14): print('%5.2f %% %s'%(v*100/N,k))
