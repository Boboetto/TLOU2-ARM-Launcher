# tranames.py <name>: the failures of tra.sh with the names of the programs and the archives they come from, without the developers' own (-profile, -debug, ...)
import sys,re,collections
S='work/s/'; M='/run/media/armada/FF4Y7/tlou2-work/all3.merged.from'
N={}
for l in open(S+'shnames.txt',errors='replace'):
    p=l.split(None,1)
    if len(p)==2: N[int(p[0],16)]=p[1].strip()
bad=[]
for l in open(S+sys.argv[1]+'.bad',errors='replace'):
    m=re.match(r'([0-9a-f]+) (0x[0-9a-f]+) (type \d, \d+ words): (.*)',l)
    if m: bad.append((m[1],int(m[2],16),m[3],m[4]))
want={b[0] for b in bad}; F={}
for l in open(M):
    p=l.split()
    if p[0] in want: F[p[0]]=p[1:]
dev=0; G=collections.defaultdict(list)
for h,s,t,e in bad:
    n=N.get(s) or N.get(s>>32) or '?'
    if re.search(r'profile|debug|Debug|Profile',n): dev+=1; continue
    G[re.sub(r'0x[0-9a-f]+|\d{3,}','N',e)[:110]].append((n,s,t,F.get(h,['?'])[1:3] if h in F else '?'))
print('developers only',dev,'others',sum(map(len,G.values())))
for e,v in sorted(G.items(),key=lambda x:-len(x[1])):
    print(len(v),e)
    for n,s,t,f in v[:int(sys.argv[2]) if len(sys.argv)>2 else 6]: print('     ',n[:70],hex(s),t,*f)
