# prgcut.py <list> <out.prg> <hash>...        : a list with only these programs
# prgcut.py <list> <out prefix> --from=<n> --parts=<k> : the programs from number n on, in k files
import sys,struct,os,shutil
f=open(sys.argv[1],'rb',1<<20); end=os.path.getsize(sys.argv[1]); a=sys.argv[3:]
opt=dict(x[2:].split('=') for x in a if x.startswith('--')); want={int(x,16) for x in a if not x.startswith('--')}
o=0; pos=[]
out=open(sys.argv[2],'wb') if want else None
while o<end:
    f.seek(o); h=f.read(12)
    if len(h)<12: break
    k,w=struct.unpack('<QI',h); n=40+w*4; pos.append(o)
    if k in want: f.seek(o); out.write(f.read(n))
    o+=n
print(len(pos),'programs')
if not want:
    a0=int(opt['from']); K=int(opt['parts']); pos.append(o); m=len(pos)-1; st=[a0+(m-a0)*i//K for i in range(K+1)]
    for i in range(K):
        f.seek(pos[st[i]]); left=pos[st[i+1]]-pos[st[i]]
        with open(f'{sys.argv[2]}-{i+1}.prg','wb') as g:
            while left: b=f.read(min(left,1<<22)); g.write(b); left-=len(b)
        print(i+1,st[i],st[i+1])
