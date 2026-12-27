# blink.py <film.rgb>... : single frames that differ from both neighbours while these are alike, per 500 frames (count / how many blocks); PIL only
import sys,os
from PIL import Image,ImageChops
F=43200
for f in sys.argv[1:]:
    n=os.path.getsize(f)//F; h=open(f,'rb'); im=[]; out={}; ex=[]
    for i in range(n):
        im.append(Image.frombytes('RGB',(160,90),h.read(F)).convert('L').reduce((8,6)))
        if len(im)<3: continue
        if len(im)>3: im.pop(0)
        a,b,c=im
        d1=ImageChops.difference(a,b).tobytes(); d2=ImageChops.difference(b,c).tobytes(); d3=ImageChops.difference(a,c).tobytes()
        k=sum(1 for x,y,z in zip(d1,d2,d3) if x>5 and y>5 and z*3<min(x,y))
        if k>=5: out[i//500]=out.get(i//500,0)+1; ex.append((i-1,k))
    print(os.path.basename(f)[:-4],n,'total',len(ex),' '.join('%d:%d'%(k*500,v) for k,v in sorted(out.items())),flush=True)
    if len(sys.argv)==2: print(ex[:80])
