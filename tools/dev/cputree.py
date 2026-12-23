"""cputree.py <maps file> <sample file> [min %] [root function]: the command thread's time as a tree (SHADPS4_SAMPLE_GPU_THREAD), with the functions of libc; env LAST=<samples>, DEPTH=<levels>"""
import sys,struct,collections,subprocess,re,os
mapsf,data=sys.argv[1:3]; MIN=float(sys.argv[3]) if len(sys.argv)>3 else 1.0; ROOT=sys.argv[4] if len(sys.argv)>4 else None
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
libs={}
def lib(f,a):
    if f not in libs:
        t=[]
        if os.path.exists(f):
            for l in subprocess.run(['distrobox','enter','shadps4-dev','--','nm','-D','--defined-only','/run/host'+f if not f.startswith('/home') and not f.startswith('/var/home') else f],stdin=subprocess.DEVNULL,capture_output=True,text=True).stdout.split('\n'):
                p=l.split()
                if len(p)==3 and p[1] in 'TtWi': t.append((int(p[0],16),p[2].split('@')[0]))
        libs[f]=sorted(t)
    import bisect
    t=libs[f]; i=bisect.bisect_right(t,(a,'~'))-1
    return f.split('/')[-1].split('.so')[0]+':'+(t[i][1] if i>=0 else '?')
recs=[]
with open(data,'rb') as f:
    while True:
        b=f.read(128)
        if len(b)<128: break
        r=struct.unpack('<16Q',b)
        if r[0]==0: break
        recs.append(r)
recs=recs[-int(os.environ.get('LAST','24000')):]; T=len(recs); chains=collections.Counter(); want=set()
for r in recs:
    c=[]
    for i,x in enumerate(r[1:]):
        if not x: continue
        f,a=M(x)
        if f==exe: a-=4 if i else 0; c.append(a); want.add(a)
        elif i==0: c.append(('kernel ' if r[0]==1 else '')+lib(f,a))
    chains[tuple(c)]+=1
want=sorted(want)
o=subprocess.run(['distrobox','enter','shadps4-dev','--','llvm-symbolizer','--obj='+exe,'--functions=linkage','--demangle'],input='\n'.join(map(hex,want))+'\n',capture_output=True,text=True).stdout
def short(s):
    d=0; t=''
    for ch in s:
        if ch=='<': d+=1
        if d==0: t+=ch
        if ch=='>': d-=1
        if ch=='(' and d==0: t=t[:-1]; break
    return t.split(' ')[-1][-46:]
names={}
for a,b in zip(want,[b for b in o.split('\n\n') if b.strip()]):
    L=b.split('\n'); names[a]=[short(L[i]) for i in range(0,len(L)-1,2)]
bad=re.compile(r'^(std::|__|_M_|_S_|operator|resume|l$|first$|begin|end$|get$|data$|size|max|min|construct|forward|_Rb|ScopeMarker|vk::|.*::operator|.*::resume|_Hash)')
tree=lambda: [0,collections.defaultdict(tree)]
root=tree()
for c,n in chains.items():
    p=[]
    for x in reversed(c):
        for s in ([x] if isinstance(x,str) else reversed(names.get(x,['?']))):
            if not bad.match(s) and (not p or p[-1]!=s) and s: p.append(s)
    if ROOT:
        if ROOT not in p: continue
        p=p[p.index(ROOT):]
    t=root; t[0]+=n
    for s in p: t=t[1][s]; t[0]+=n
D=int(os.environ.get('DEPTH','12'))
def show(t,d):
    for k,v in sorted(t[1].items(),key=lambda x:-x[1][0]):
        if 100*v[0]/T>=MIN and d<D: print('%5.1f %s%s'%(100*v[0]/T,'  '*d,k)); show(v,d+1)
print('samples',T); show(root,0)
