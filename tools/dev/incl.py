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
inc=collections.Counter(); ext=collections.Counter(); line=collections.Counter()
for c in chains:
    seen=set(); lead=None
    for i,ip in enumerate(c):
        f,a=mod(ip if i==0 else ip-4)
        if f==exe:
            for j,(n,loc) in enumerate(names.get(a,[])):
                seen.add(n)
            if lead is None and names.get(a):
                lead=True; f0=os.path.basename(mod(c[0])[0])
                if f0!='shadps4': ext[(f0,names[a][-1][0],names[a][-1][1])]+=1
                line[(names[a][-1][0],names[a][-1][1])]+=1
    for n in seen: inc[n]+=1
t=len(chains); print('samples',t); print('--- inclusive')
for k,n in inc.most_common(N): print(f'{100*n/t:5.1f}% {k}')
print('--- libraries, by caller')
for k,n in ext.most_common(N): print(f'{100*n/t:5.1f}% {k[0][:22]} <- {k[1]} {k[2]}')
print('--- own+library cost by line of the outer function')
for k,n in line.most_common(N//2): print(f'{100*n/t:5.1f}% {k[0]} {k[1]}')
