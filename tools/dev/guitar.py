"""guitar.py <film.rgb> <first> <last> x0 y0 x1 y1 [out.png]: colour of one block in every frame of a film (160x90); sudden jumps against slow changes"""
import sys,os
F=sys.argv[1]; a,b,x0,y0,x1,y1=map(int,sys.argv[2:8]); Z=43200; n=os.path.getsize(F)//Z; f=open(F,'rb'); b=min(b,n)
v=[]
for i in range(a,b):
    f.seek(i*Z); d=f.read(Z); s=[0,0,0]
    for y in range(y0,y1):
        r=d[(y*160+x0)*3:(y*160+x1)*3]
        for c in range(3): s[c]+=sum(r[c::3])
    k=(y1-y0)*(x1-x0); v.append([c/k for c in s])
print(n,'frames'); w=[r[0]-r[2] for r in v]; l=[sum(r)/3 for r in v]
j=[]
for i in range(2,len(v)-2):
    m=lambda q:(q[i-2]+q[i-1])/2
    m2=lambda q:(q[i+1]+q[i+2])/2
    one=min(abs(w[i]-m(w)),abs(w[i]-m2(w)))+min(abs(l[i]-m(l)),abs(l[i]-m2(l))); step=abs(m(w)-m2(w))+abs(m(l)-m2(l))
    j.append((max(one,step),a+i,one,step))
print('largest changes (size, frame, single picture, step):',[(round(x,1),i,round(o,1),round(s,1)) for x,i,o,s in sorted(j,reverse=True)[:12]])
st=max(1,len(v)//40); print('warmth R-B / brightness:',' '.join('%d:%.0f/%.0f'%(a+i,w[i],l[i]) for i in range(0,len(v),st)))
