# waitview.py <film.rgb> <reference film> <reference frame> <seconds> : waits until the film shows the same view (blocks that differ little), at most so many seconds
import sys,os,time
from PIL import Image,ImageChops
F=43200; f,r,n,t=sys.argv[1],sys.argv[2],int(sys.argv[3]),float(sys.argv[4])
def fr(p,i):
    with open(p,'rb') as h: h.seek(i*F); return Image.frombytes('RGB',(160,90),h.read(F)).convert('L').reduce((8,6))
ref=fr(r,n); e=time.time()+t; hit=0
while time.time()<e:
    time.sleep(2)
    try: k=os.path.getsize(f)//F
    except OSError: continue
    if k<3: continue
    d=ImageChops.difference(ref,fr(f,k-2)).tobytes(); bad=sum(1 for x in d if x>6)
    hit=hit+1 if bad<70 else 0
    if hit>=2: print('view reached at film frame',k,'blocks that differ',bad); sys.exit(0)
print('view not reached'); sys.exit(1)
