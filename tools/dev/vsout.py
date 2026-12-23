# vsout.py <frame lines> <spv folder>: vertices of the draws without pixel shader, by vertex shader, and how many outputs besides the position it has
import re,sys,struct,glob,collections
d=collections.defaultdict(lambda:[0,0]); cur=None; tot=[0,0]
for l in open(sys.argv[1],errors='replace'):
    m=re.match(r' pass \d+ (\w+) (.*)',l)
    if m:
        cur=None
        if m[1]=='DRAW': cur=re.findall(r'(?:^| )(0x[0-9a-f]+)(?= |$)',re.sub(r'ud4-8.*','',m[2]))
        continue
    m=re.search(r'state: indices (\d+)(?: x ?(\d+)| instances (\d+))?',l)
    if m and cur:
        n=int(m[1])*int(m[2] or m[3] or 1); tot[len(cur)>1]+=n
        if len(cur)==1: d[cur[0]][0]+=1; d[cur[0]][1]+=n
print('vertices without pixel shader %d, with %d'%tuple(tot))
def outs(f):
    w=open(f,'rb').read(); w=struct.unpack('<%dI'%(len(w)//4),w); i=5; loc={}; var=set(); bi={}
    while i<len(w):
        n=w[i]>>16; op=w[i]&0xffff
        if op==71 and w[i+2]==30: loc[w[i+1]]=w[i+3]
        if op==71 and w[i+2]==11: bi[w[i+1]]=w[i+3]
        if op==59 and w[i+3]==3: var.add(w[i+2])
        if op==54: break
        i+=n
    return len([v for v in var if v in loc]), len(w)
for h,(n,v) in sorted(d.items(),key=lambda x:-x[1][1])[:22]:
    f=glob.glob('%s/0x%016x_*.spv'%(sys.argv[2],int(h,16))) or glob.glob('%s/%s_*.spv'%(sys.argv[2],h))
    print('%-20s draws %5d vertices %9d  %s'%(h,n,v,[outs(x) for x in f[:3]]))
