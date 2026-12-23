"""swing2.py <film.rgb> <from> <to>: brightness of the pictures and jumps that come back within a few pictures (flicker), per region 4x3"""
import sys
f=open(sys.argv[1],'rb'); a=int(sys.argv[2]); b=int(sys.argv[3]); W,H=160,90; N=W*H*3
f.seek(0,2); n=f.tell()//N; b=min(b,n)
def regions(d):
    r=[]
    for ry in range(3):
        for rx in range(4):
            s=0;c=0
            for y in range(ry*30,ry*30+30,3):
                o=(y*W+rx*40)*3
                s+=sum(d[o:o+120:4]); c+=30
            r.append(s/c)
    return r
R=[]
for i in range(a,b):
    f.seek(i*N); R.append(regions(f.read(N)))
hits=[]
for i in range(3,len(R)-3):
    for k in range(12):
        x=R[i][k]
        for w in (1,2,3):
            p=R[i-w][k]; q=R[i+w][k]
            if abs(p-q)<4 and abs(x-p)>12 and abs(x-q)>12:
                hits.append((a+i,k,round(p),round(x),round(q),w)); break
print('pictures',a,b,'hits',len(hits))
last=-99;groups=[]
for h in hits:
    if h[0]-last>12: groups.append([])
    groups[-1].append(h); last=h[0]
for g in groups[:40]: print('pictures %d-%d (%.1f s): %d hits, regions %s, e.g. %s'%(g[0][0],g[-1][0],g[0][0]/25,len(g),sorted({x[1] for x in g}),g[0][2:]))
