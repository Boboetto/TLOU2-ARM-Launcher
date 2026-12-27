# cpjobs.py <name> <from ms> <to ms>: jobs of the game's workers in this window: when, how long, on how many workers
import sys; sys.argv=[sys.argv[0],sys.argv[1],sys.argv[2],str(float(sys.argv[3])-float(sys.argv[2]))]
import re,collections,importlib.util
sp=importlib.util.spec_from_file_location('cpath','work/s/cpath.py'); c=importlib.util.module_from_spec(sp); sp.loader.exec_module(c)
T0=c.T0; T1=T0+c.LN
def job(st):
    for i,x in enumerate(st):
        if 'F_16e4620' in x and i: return re.search(r'F_\w+',st[i-1])[0] if 'F_' in st[i-1] else st[i-1][:20]
    return 'loop' if any('F_16c6b80' in x for x in st) else '?'
J=collections.defaultdict(list); by=collections.defaultdict(list)
for t,th,cpu,st in c.S:
    if c.tn.get(th,'').startswith('NdJob') and T0<=t<T1: by[th].append((t,job(st)))
for th,l in by.items():
    for t,j in l: J[j].append((t,th))
print('job          samples(0.67 ms) workers  first   last | spread over the window')
B=100
for j,l in sorted(J.items(),key=lambda x:min(x[1])[0]):
    if len(l)<2: continue
    h=[0]*B
    for t,_ in l: h[int((t-T0)/(T1-T0)*B)]+=1
    print('%-12s %5d %2d %7.1f %7.1f |%s'%(j,len(l),len({x[1] for x in l}),min(l)[0],max(l)[0],''.join('.' if not v else str(min(9,v)) for v in h)))
