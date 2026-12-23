"""shadow.py <SHADPS4_SHADOW_LOG file>: which shadow maps are drawn the same way in one frame and the next"""
import sys,collections
frames=collections.defaultdict(lambda: collections.OrderedDict())
cur=None
for l in open(sys.argv[1]):
    head,_,words=l.partition(' |'); h=head.split()
    if h[0]=='D':
        f=int(h[1]); key=(h[2],h[3],h[4])
        cur=dict(vs=h[5],fs=h[6],index=h[7],n=h[8],inst=h[9],ind=h[10],flat=words.split(),bufs=[])
        frames[f].setdefault(key,[]).append(cur)
    else: cur['bufs'].append((int(h[1]),h[2],h[3],h[4],words.split()))
for f,m in frames.items():
    print('frame',f,len(m),'maps',sum(map(len,m.values())),'draws')
    for k,d in m.items():
        p=frames.get(f-1,{}).get(k)
        s=''
        if p:
            same=sum(1 for a,b in zip(d,p) if (a['vs'],a['index'],a['n'],a['inst'])==(b['vs'],b['index'],b['n'],b['inst']))
            whole=sum(1 for a,b in zip(d,p) if a['vs']==b['vs'] and a['flat']==b['flat'])
            bufs=sum(1 for a,b in zip(d,p) if a['vs']==b['vs'] and [x[4] for x in a['bufs']]==[x[4] for x in b['bufs']])
            s=f'before {len(p)}, same shader+indices {same}, same words {whole}, same buffer contents {bufs}'
        print('  ',*k,len(d),'draws',sum(int(x["n"])*int(x["inst"]) for x in d),'indices, indirect',sum(x['ind']!='0' for x in d),s)
