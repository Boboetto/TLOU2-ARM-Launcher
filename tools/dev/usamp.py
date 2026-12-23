"""usamp.py <maps file> <sample file> [n] [binary]: time of the command thread per function (SHADPS4_SAMPLE_GPU_THREAD): inclusive, then the innermost shadps4 function (env LAST=<samples>)"""
import sys,struct,collections,subprocess,re,os
mapsf,data=sys.argv[1:3]; N=int(sys.argv[3]) if len(sys.argv)>3 else 40; binary=sys.argv[4] if len(sys.argv)>4 else None
maps=[]; first={}
for l in open(mapsf):
    a=l.split(None,5)
    if len(a)<6: continue
    lo,hi=[int(x,16) for x in a[0].split('-')]; f=a[5].strip(); first.setdefault(f,lo-int(a[2],16))
    if 'x' in a[1]: maps.append((lo,hi,f))
exe=next(m[2] for m in maps if m[2].endswith('/shadps4')); cache={}
def M(ip):
    if ip not in cache: cache[ip]=next(((m[2],ip-first[m[2]]) for m in maps if m[0]<=ip<m[1]),('?',ip))
    return cache[ip]
recs=[]
with open(data,'rb') as f:
    while True:
        b=f.read(128)
        if len(b)<128: break
        r=struct.unpack('<16Q',b)
        if r[0]==0: break
        recs.append(r)
recs=recs[-int(os.environ.get('LAST','20000')):]; T=len(recs)
chains=collections.Counter(); want=set()
for r in recs:
    c=[]
    for i,x in enumerate(r[1:]):
        if not x: continue
        f,a=M(x)
        if f==exe: c.append(a-(4 if i else 0))
        elif i==0: c.append(('~'+f.split('/')[-1],r[0]))
    chains[tuple(c)]+=1; want.update(a for a in c if isinstance(a,int))
want=sorted(want)
o=subprocess.run(['distrobox','enter','shadps4-dev','--','llvm-symbolizer','--obj='+(binary or exe),'--functions=linkage','--demangle'],input='\n'.join(map(hex,want))+'\n',capture_output=True,text=True).stdout
names={}
short=lambda s: re.sub(r'<.*>','<>',re.sub(r'\(.*','',s))[-60:]
for a,b in zip(want,[b for b in o.split('\n\n') if b.strip()]):
    L=b.split('\n'); names[a]=[short(L[i]) for i in range(0,len(L)-1,2)]
inc=collections.Counter(); leaf=collections.Counter(); lib=collections.Counter()
for c,n in chains.items():
    seen=set(); mine=None
    for x in c:
        if isinstance(x,tuple): lib[x[0]+(' kernel' if x[1]==1 else '')]+=n; continue
        for s in names.get(x,['?']):
            mine=mine or s; seen.add(s)
    for s in seen: inc[s]+=n
    leaf[mine or '?']+=n
print('samples',T); print('outside:',', '.join('%s %.1f%%'%(k,100*v/T) for k,v in lib.most_common(8)))
print('--- inclusive'); [print('%5.1f %%  %s'%(100*v/T,k)) for k,v in inc.most_common(N)]
print('--- innermost'); [print('%5.1f %%  %s'%(100*v/T,k)) for k,v in leaf.most_common(N//2)]
