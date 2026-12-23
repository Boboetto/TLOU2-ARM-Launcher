"""incl.py <maps file> <perf data> [n]: inclusive cost per shadps4 function, and which shadps4 function calls the outside libraries"""
import sys,subprocess,collections,os,re
mapsf,data=sys.argv[1:3]; N=int(sys.argv[3]) if len(sys.argv)>3 else 40; R='/home/armada/Progetti/TLOU2-ARM/'; maps=[]; first={}
for l in open(mapsf):
    a=l.split(None,5)
    if len(a)<6: continue
    lo,hi=[int(x,16) for x in a[0].split('-')]; f=a[5].strip(); first.setdefault(f,lo-int(a[2],16))
    if 'x' in a[1]: maps.append((lo,hi,f))
env=dict(os.environ,LD_LIBRARY_PATH=R+'opt/perf/lib')
out=subprocess.run([R+'opt/perf/perf','script','-i',data,'-F','ip'],env=env,capture_output=True,text=True).stdout
chains=[]; cur=[]
for l in out.split('\n'):
    l=l.strip()
    if not l:
        if cur: chains.append(cur); cur=[]
        continue
    m=re.match(r'([0-9a-f]+)',l)
    if m: cur.append(int(m[1],16))
if cur: chains.append(cur)
cache={}
def mod(ip):
    if ip not in cache:
        cache[ip]=('[kernel]',ip) if ip>>63 else next(((m[2],ip-first[m[2]]) for m in maps if m[0]<=ip<m[1]),('?',ip))
    return cache[ip]
exe=next(m[2] for m in maps if m[2].endswith('/shadps4'))
want=sorted({mod(ip if i==0 else ip-4)[1] for c in chains for i,ip in enumerate(c) if mod(ip if i==0 else ip-4)[0]==exe})
o=subprocess.run(['distrobox','enter','shadps4-dev','--','llvm-symbolizer','--obj='+exe,'--functions=linkage','--demangle'],input='\n'.join(map(hex,want))+'\n',capture_output=True,text=True).stdout
def clean(s): 
    s=re.sub(r'\(.*','',s); return s[-70:]
names={}
for a,b in zip(want,[b for b in o.split('\n\n') if b.strip()]):
    L=b.split('\n'); names[a]=[(clean(L[i]),L[i+1].split('/')[-1] if i+1<len(L) else '') for i in range(0,len(L)-1,2)]

F=sys.argv[4] if len(sys.argv)>4 else None
self_=collections.Counter(); lines=collections.Counter(); outer=collections.Counter(); n=0
for c in chains:
    f,a=mod(c[0])
    if F:
        hit=[x for i,ip in enumerate(c) for x in [mod(ip if i==0 else ip-4)] if x[0]==exe for nm,_ in names.get(x[1],[]) if nm.endswith(F)]
        if not hit: continue
    n+=1
    if f!=exe: self_[os.path.basename(f)]+=1; outer[os.path.basename(f)]+=1; continue
    L=names.get(a) or [('?','?')]
    self_[L[0][0]]+=1; outer[L[-1][0]]+=1; lines[(L[0][1], L[0][0][-34:], ' < '.join(x[1] for x in L[1:5]))]+=1
t=len(chains); print('samples',t,'matching',n)
print('--- physical function, self'); [print(f'{100*v/t:5.1f}% {k}') for k,v in outer.most_common(N)]
print('--- innermost function, self'); [print(f'{100*v/t:5.1f}% {k}') for k,v in self_.most_common(N)]
print('--- lines'); [print(f'{100*v/t:5.2f}% {k[0]} {k[1]} < {k[2]}') for k,v in lines.most_common(N*2)]
