"""jumpsheet.py <out.png> <film:frame> ...: each jump with the frame before and after it, brightened"""
import sys
from PIL import Image,ImageDraw
L=sys.argv[2:]; S=Image.new('RGB',(3*200*3+20,112*((len(L)+2)//3))); d=ImageDraw.Draw(S)
for i,x in enumerate(L):
    r,n=x.split(':');n=int(n);F=open(f'work/light/{r}.rgb','rb')
    for k in range(3):
        F.seek((n-1+k)*43200);b=F.read(43200)
        if len(b)==43200: S.paste(Image.frombytes('RGB',(160,90),b).resize((200,112)).point(lambda v:min(255,int(v*1.7))),((i%3)*606+k*200,i//3*112))
    d.text(((i%3)*606+2,i//3*112+2),x,fill=(255,255,0))
S.save(sys.argv[1])
