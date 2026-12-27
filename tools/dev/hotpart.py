# hotpart.py <game folder with Part*.cpp> <list of functions> <out folder> <groups>: takes the functions of the list out of the parts and puts
# them into a few files, callers beside their callees, so that a build with a profile only has to compile these
import re,sys,glob,os,collections
G,LIST,OUT,N=sys.argv[1],sys.argv[2],sys.argv[3],int(sys.argv[4]); os.makedirs(OUT,exist_ok=True)
want=[re.search(r'F_[0-9a-f]+',l)[0] for l in open(LIST) if 'F_' in l]; ws=set(want); body={}; where={}; own=collections.defaultdict(set)
for p in sorted(glob.glob(G+'/Part*.cpp')):
    cur=None; buf=[]; pre=True
    for l in open(p):
        if cur:
            buf.append(l)
            if l.startswith('}'): body[cur]=''.join(buf); where[cur]=p; cur=None
        elif l.startswith('void F_'):
            pre=False; f=re.match(r'void (F_[0-9a-f]+)\(',l)[1]
            if f in ws: cur=f; buf=[l]
        elif pre:
            m=re.match(r'(?:\w[\w:<>* ]*) (rx_\w+)\(',l)
            if m: own[p].add(m[1])
# the helpers of our own patches for the game's idle workers (idle_patch.py), which stand at the head of the parts that use them
head=open(G+'/Part0000.cpp').read().split('\nnamespace rx_guest {')[0]; assert 'RX_IDLE_WORKERS' in head
print(len(want),'wanted',len(body),'found',sum(map(len,body.values()))/1e6,'MB of source')
bad=[f for f in body if any(o+'(' in body[f] for o in own[where[f]])]
print('use helpers of their part, left there:',bad)
bad.append('F_17501d0') if 'F_17501d0' in body else None # with counters it takes for ever
for f in bad: del body[f]
calls=collections.Counter()
for f,b in body.items():
    for g in re.findall(r'\b(F_[0-9a-f]+)\(ctx\)',b):
        if g in body and g!=f: calls[f,g]+=1
print(len(calls),'edges between them')
# callers and callees together, the hottest first, no group larger than its share
rank={f:i for i,f in enumerate(want)}; lim=sum(map(len,body.values()))/N*1.25; grp={f:f for f in body}; size={f:len(body[f]) for f in body}
def find(f):
    while grp[f]!=f: f=grp[f]
    return f
for (a,b),n in sorted(calls.items(),key=lambda x:min(rank[x[0][0]],rank[x[0][1]])+max(rank[x[0][0]],rank[x[0][1]])/4):
    a,b=find(a),find(b)
    if a!=b and size[a]+size[b]<=lim: grp[b]=a; size[a]+=size[b]
roots=sorted({find(f) for f in body},key=lambda r:-size[r]); bins=[[0,[]] for _ in range(N)]
for r in roots: b=min(bins); b[0]+=size[r]; b[1].append(r)
members=collections.defaultdict(list)
for f in want:
    if f in body: members[find(f)].append(f)
inside=sum(1 for (a,b) in calls if find(a)==find(b)); print('edges inside a group',inside)
for i,(s,rs) in enumerate(bins):
    with open(f'{OUT}/Hot{i:02}.cpp','w') as o:
        o.write(head+'\nnamespace rx_guest {\n\n')
        for r in rs:
            for f in members[r]: o.write(body[f]+'\n')
        o.write('} // namespace rx_guest\n')
    print(f'Hot{i:02}',round(s/1e6,2),'MB',sum(len(members[r]) for r in rs),'functions')
