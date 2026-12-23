# swing.py <film.rgb> [every]: how much of the picture swings to and fro (frame i against i+1, less i against i+6), for stretches of frames
import sys,os
F=sys.argv[1]; Z=43200; n=os.path.getsize(F)//Z; f=open(F,'rb'); step=int(sys.argv[2]) if len(sys.argv)>2 else 60
def fr(i): f.seek(i*Z); return f.read(Z)[::11]
def df(a,b): return sum(abs(x-y) for x,y in zip(a,b))/len(a)
out=[]
for i in range(0,n-8,step):
    a=fr(i); o,t,s=df(a,fr(i+1)),df(a,fr(i+2)),df(a,fr(i+6)); out.append('%d:%.0f/%.0f/%.0f%s'%(i,o,t,s,'*' if o>8 and s<o/3 else ''))
print(n,'frames, difference after 1/2/6 frames (* = swings):',' '.join(out)); print('stretches that swing:',sum(x.endswith('*') for x in out),'of',len(out))
