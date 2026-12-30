# blink.py <film.rgb> [last n frames] [out.png]: finds single frames that differ from both neighbours while those agree, and where (grid of 16x9 cells)
import sys,os
from PIL import Image,ImageChops,ImageStat
f=sys.argv[1]; n=int(sys.argv[2]) if len(sys.argv)>2 else 700; W,H=160,90; B=W*H*3
tot=os.path.getsize(f)//B; a=max(tot-n,0); fh=open(f,'rb'); fh.seek(a*B)
fr=[Image.frombytes('RGB',(W,H),fh.read(B)).convert('L') for _ in range(tot-a)]
full=lambda i:(fh.seek((a+i)*B),Image.frombytes('RGB',(W,H),fh.read(B)))[1]
hits=[]
small=lambda im:im.resize((16,9),Image.BOX)
for i in range(1,len(fr)-1):
    p,c,q=fr[i-1],fr[i],fr[i+1]
    d1=small(ImageChops.difference(c,p)).getdata(); d2=small(ImageChops.difference(c,q)).getdata(); d3=small(ImageChops.difference(p,q)).getdata()
    s=[min(x,y)-z for x,y,z in zip(d1,d2,d3)]
    m=max(s)
    if m>=6: k=s.index(m); hits.append((m,i,k%16,k//16,sum(1 for x in s if x>=6)))
print(f,'frames',tot,'looked at',len(fr),'single wrong frames',len(hits))
cells={}
for m,i,x,y,c in hits: cells[(x,y)]=cells.get((x,y),0)+1
print('cells (x of 16, y of 9):',sorted(cells.items(),key=lambda t:-t[1])[:10])
for h in sorted(hits,reverse=True)[:14]: print('strength %d frame %d cell %d,%d cells touched %d'%(h[0],a+h[1],h[2],h[3],h[4]))
if len(sys.argv)>3 and hits:
    top=sorted(hits,reverse=True)[:6]; o=Image.new('RGB',(W*3*3,H*3*len(top)))
    for r,(m,i,x,y,c) in enumerate(top):
        for k in range(3): o.paste(full(i-1+k).resize((W*3,H*3)),(k*W*3,r*H*3))
    o.save(sys.argv[3])
