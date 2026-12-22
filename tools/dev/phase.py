"""phase.py <maps> <perf data>: what every thread does while the command thread is idle (the game prepares the next frame), by time to its next start"""
import sys,subprocess,collections,os,re,bisect
mapsf,data=sys.argv[1:3]; R='/home/armada/Progetti/TLOU2-ARM/'; maps=[]; first={}
for l in open(mapsf):
    a=l.split(None,5)
    if len(a)<6: continue
    lo,hi=[int(x,16) for x in a[0].split('-')]; f=a[5].strip(); first.setdefault(f,lo-int(a[2],16))
    if 'x' in a[1]: maps.append((lo,hi,f))
env=dict(os.environ,LD_LIBRARY_PATH=R+'opt/perf/lib')
out=subprocess.run([R+'opt/perf/perf','script','-i',data,'-F','comm,tid,time,ip'],env=env,capture_output=True,text=True).stdout
S=[];cur=None
for l in out.split('\n'):
    m=re.match(r'(\S.*?)\s+(\d+)\s+([0-9.]+):\s*$',l)
    if m: cur=[m[1],m[2],float(m[3])*1e3,[]]; S.append(cur); continue
    m=re.match(r'\s+([0-9a-f]+)',l)
    if m and cur: cur[3].append(int(m[1],16))
def mod(ip):
    if ip>>63: return('[kernel]',ip)
    return next(((m[2],ip-first[m[2]]) for m in maps if m[0]<=ip<m[1]),('?',ip))
cache={}
want=collections.defaultdict(set)
for c in S:
    for i,ip in enumerate(c[3][:14]):
        k=ip if i==0 else ip-4
        if k not in cache: cache[k]=mod(k)
        f,o=cache[k]
        if f.endswith(('shadps4','.so')): want[f].add(o)
names={}
for f,os_ in want.items():
    if 'librx' not in f and not f.endswith(('/shadps4','libshadguestcpu.so')): continue
    w=sorted(os_); o=subprocess.run(['distrobox','enter','shadps4-dev','--','llvm-symbolizer','--obj='+f,'--functions=linkage','--demangle','--no-inlines'],input='\n'.join(map(hex,w))+'\n',capture_output=True,text=True).stdout.split('\n\n')
    for a,b in zip(w,o): names[(f,a)]=re.sub(r'\(.*','',b.split('\n')[0])[-60:]
def nm(k): f,o=cache[k]; return names.get((f,o)) or f.split('/')[-1]
cp=sorted(c[2] for c in S if 'GpuComm' in c[0]); starts=[b for a,b in zip(cp,cp[1:]) if b-a>4]
ends=[a for a,b in zip(cp,cp[1:]) if b-a>4]
print('frames',len(starts),'idle gaps ms:',[round(b-a,1) for a,b in zip(ends,starts)][:16],'between starts:',[round(b-a,1) for a,b in zip(starts,starts[1:])][:16])
W=float(sys.argv[3]) if len(sys.argv)>3 else 12
bins=collections.defaultdict(collections.Counter); th=collections.Counter()
for n,t,tm,ch in S:
    i=bisect.bisect_left(starts,tm)
    if i==len(starts) or not ch: continue
    d=starts[i]-tm
    if d>W: continue
    game=next((nm(ip if j==0 else ip-4) for j,ip in enumerate(ch[:14]) if 'librx' in cache[ip if j==0 else ip-4][0]),None)
    leaf=nm(ch[0]); th[n]+=1
    bins[int(d//2)][(n[:16],game or '',leaf)]+=1
print('threads:',th.most_common(12))
for b in sorted(bins,reverse=True):
    tot=sum(bins[b].values()); print(f'-- {b*2+2}..{b*2} ms before the start: {tot/5/len(starts)/2:.1f} cores'); [print(f'   {c/tot*100:4.0f}% {k}') for k,c in bins[b].most_common(7)]
