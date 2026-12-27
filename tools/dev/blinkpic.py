# blinkpic.py <film.rgb> <out.jpg> <from> <to> <count> : the strongest single wrong frames: before | wrong | after, brightened
import sys,os
from PIL import Image,ImageChops,ImageDraw
F=43200; f,o=sys.argv[1:3]; a,b,cnt=map(int,sys.argv[3:6]); h=open(f,'rb')
def fr(i): h.seek(i*F); return Image.frombytes('RGB',(160,90),h.read(F))
r=[]; im=[]
for i in range(a,b):
    im.append(fr(i).convert('L').reduce((8,6)))
    if len(im)<3: continue
    if len(im)>3: im.pop(0)
    x,y,z=im; d1=ImageChops.difference(x,y).tobytes(); d2=ImageChops.difference(y,z).tobytes(); d3=ImageChops.difference(x,z).tobytes()
    k=sum(1 for p,q,s in zip(d1,d2,d3) if p>5 and q>5 and s*3<min(p,q))
    if k>=5: r.append((k,i-1))
r.sort(reverse=True); pick=[]
for k,i in r:
    if all(abs(i-j)>25 for j in pick): pick.append(i)
    if len(pick)==cnt: break
pick.sort(); s=Image.new('RGB',(3*322*2,182*((len(pick)+1)//2)))
for n,i in enumerate(pick):
    for c in range(3):
        g=fr(i-1+c).resize((320,180)).point(lambda v:min(255,int((v/255)**.6*255*1.3))); s.paste(g,((n%2)*3*322+c*322,182*(n//2)))
    ImageDraw.Draw(s).text(((n%2)*966+4,182*(n//2)+4),str(i),fill=(255,255,0))
s.save(o,quality=88); print(pick)
