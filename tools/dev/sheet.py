"""sheet.py <film.rgb> <from> <to> <step> <out.jpg> [columns] [brightness %]: numbered pictures of a small film (160x90) on one sheet"""
import sys,subprocess
from PIL import Image,ImageDraw
F,a,b,s,out=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]),sys.argv[5]; c=int(sys.argv[6]) if len(sys.argv)>6 else 10; g=int(sys.argv[7])/100 if len(sys.argv)>7 else 1.6
Z=43200; f=open(F,'rb'); t=[]
for k in range(a,b,s):
    f.seek(k*Z); p=f.read(Z)
    if len(p)<Z: break
    im=Image.frombytes('RGB',(160,90),p).point(lambda v: min(255,int(v*g))); ImageDraw.Draw(im).text((2,1),str(k),fill=(255,255,0)); t.append(im)
S=Image.new('RGB',(160*c,90*((len(t)+c-1)//c)))
for i,im in enumerate(t): S.paste(im,(160*(i%c),90*(i//c)))
S.save(out,quality=85); print(len(t),'pictures')
