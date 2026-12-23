"""ksamp.py <maps file> <sample file> [n] [binary]: where the command thread is in the kernel (SHADPS4_SAMPLE_GPU_THREAD): by libc/driver call and by shadps4 caller"""
import sys,struct,collections,subprocess,re
mapsf,data=sys.argv[1:3]; N=int(sys.argv[3]) if len(sys.argv)>3 else 25; binary=sys.argv[4] if len(sys.argv)>4 else None
maps=[]; first={}
for l in open(mapsf):
    a=l.split(None,5)
    if len(a)<6: continue
    lo,hi=[int(x,16) for x in a[0].split('-')]; f=a[5].strip(); first.setdefault(f,lo-int(a[2],16))
    if 'x' in a[1]: maps.append((lo,hi,f))
def mod(ip): return next(((m[2],ip-first[m[2]]) for m in maps if m[0]<=ip<m[1]),('?',ip))
recs=[]
with open(data,'rb') as f:
    while True:
        b=f.read(128)
        if len(b)<128: break
        r=struct.unpack('<16Q',b)
        if r[0]==0: break
        recs.append(r)
import os; recs=recs[-int(os.environ.get("LAST","20000")):]  # the scene, not the start
k=[r for r in recs if r[0]==1]; print('samples',len(recs),'in the kernel %.1f %%'%(100*len(k)/max(1,len(recs))))
exe=next(m[2] for m in maps if m[2].endswith('/shadps4'))
cache={}
def M(ip):
    if ip not in cache: cache[ip]=mod(ip)
    return cache[ip]
lib=collections.Counter(); chains=collections.Counter(); want=set()
for r in k:
    f,a=M(r[1]); lib[(f.split('/')[-1],hex(a))]+=1
    c=[M(x) for x in r[2:] if x]
    e=[a-4 for f,a in c if f==exe][:4]; want.update(e); chains[(f.split('/')[-1],hex(a),tuple(e))]+=1
want=sorted(want)
o=subprocess.run(['distrobox','enter','shadps4-dev','--','llvm-symbolizer','--obj='+(binary or exe),'--functions=linkage','--demangle'],input='\n'.join(map(hex,want))+'\n',capture_output=True,text=True).stdout
names={}
for a,b in zip(want,[b for b in o.split('\n\n') if b.strip()]):
    L=b.split('\n'); names[a]=' < '.join(re.sub(r'\(.*','',L[i])[-46:]+':'+(L[i+1].split('/')[-1].split(':')[1] if i+1<len(L) and ':' in L[i+1] else '') for i in range(0,min(len(L)-1,6),2))
for (f,a),n in lib.most_common(14): print('%5.1f %%'%(100*n/len(recs)),f,a)
print('--- by caller')
by=collections.Counter()
for (f,a,e),n in chains.items(): by[(f,a,' | '.join(names.get(x,'?') for x in e[:2]))]+=n
for (f,a,e),n in by.most_common(N): print('%5.1f %%'%(100*n/len(recs)),f,a,e[:260])
