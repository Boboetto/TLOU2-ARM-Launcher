import struct,glob,os,collections
C=os.path.expanduser('~/.local/share/shadPS4/cache/CUSA10249-arm64/')
r={}
for f in glob.glob(C+'0x*.spv'):
    w=struct.unpack('<%dI'%(os.path.getsize(f)//4),open(f,'rb').read()); i=5; cs=None
    while i<len(w):
        n=w[i]>>16; o=w[i]&0xffff
        if o==15 and w[i+1]!=5: break
        if o==16 and w[i+2]==17: cs=w[i+3:i+6]; break
        if o==54: break
        i+=max(n,1)
    if cs: r[os.path.basename(f)[2:18].lstrip('0')]=cs
d=collections.defaultdict(list)
for k,v in r.items(): d[v].append(k)
for v,k in sorted(d.items(),key=lambda x:-len(x[1])): print(v,len(k),' '.join(k))
