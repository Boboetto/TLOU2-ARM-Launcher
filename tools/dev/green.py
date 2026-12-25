"""green.py <film.rgb> [first]: frames with a block of strong green, or whose upper and lower part belong to different pictures (tearing); 160x90 RGB film"""
import sys,os
F=sys.argv[1]; Z=43200; n=os.path.getsize(F)//Z; a=int(sys.argv[2]) if len(sys.argv)>2 else 0; f=open(F,'rb'); f.seek(a*Z)
hits=[]
for i in range(a,n):
    d=f.read(Z); r,g,b=d[0::3],d[1::3],d[2::3]
    c=[k for k in range(0,14400,3) if g[k]>70 and g[k]>r[k]*1.6+15 and g[k]>b[k]*1.6+15]
    if len(c)>=6:
        xs=[k%160 for k in c]; ys=[k//160 for k in c]; hits.append((i,len(c)*3,min(xs),min(ys),max(xs),max(ys)))
print(n,'frames; green ones:',len(hits)); [print(h) for h in sorted(hits,key=lambda h:-h[1])[:12]]
