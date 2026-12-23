"""flick.py <film.rgb> [threshold]: single pictures that differ from both neighbours while these agree (flicker), per stretch of 5 s; film of SHADPS4_LIGHT_FILE, 160x90 at 25 a second. Looks at 9 regions, so that a lamp or a shadow counts too"""
import sys,os
F=sys.argv[1]; T=float(sys.argv[2]) if len(sys.argv)>2 else 5; Z=43200; W=160*3; n=os.path.getsize(F)//Z; f=open(F,'rb')
cols=[(0,159),(159,321),(321,480)]; rows=[(0,30),(30,60),(60,90)]
def regions(b):
    out=[]
    for r0,r1 in rows:
        for c0,c1 in cols: out.append(b''.join(b[y*W+c0:y*W+c1:7] for y in range(r0,r1,2)))
    return out
def d(a,b): return sum(abs(x-y) for x,y in zip(a,b))/len(a)
prev=None; cur=None; hits={}; where={}; worst=[]
for i in range(n):
    f.seek(i*Z); nxt=regions(f.read(Z))
    if prev:
        for k in range(9):
            a,b=d(prev[k],cur[k]),d(cur[k],nxt[k])
            if a>T and b>T and d(prev[k],nxt[k])<min(a,b)/2.5: hits.setdefault((i-1)//125,set()).add(i-1); where[k]=where.get(k,0)+1; worst.append((min(a,b),i-1,k))
    prev,cur=cur,nxt
tot=sum(map(len,hits.values()))
print(n,'pictures, flickering',tot,'(%.1f %%)'%(100*tot/max(1,n)),'by region',[where.get(k,0) for k in range(9)])
print('per 5 s:',' '.join('%ds:%d'%(5*k,len(v)) for k,v in sorted(hits.items())))
print('worst:',' '.join('%d(%.0f,r%d)'%(i,w,k) for w,i,k in sorted(worst,reverse=True)[:12]))
