"""cropdump.py <dump dir> <x0,y0,x1,y1> <scale> <out.png> <name start>...: crops of recorded pictures (B10G11R11, RGBA16F, R8G8B8A8, D32) side by side, brightened by the crop's own range"""
import sys,os,re,struct
from PIL import Image,ImageDraw
D,box,sc,out=sys.argv[1],[int(v) for v in sys.argv[2].split(',')],int(sys.argv[3]),sys.argv[4]
x0,y0,x1,y1=box; names=sorted(os.listdir(D)); tiles=[]
def f11(v,m):
    e,f=v>>m,v&((1<<m)-1); return f/(1<<m)*2**-14 if e==0 else (1e4 if e==31 else (1+f/(1<<m))*2.0**(e-15))
for want in sys.argv[5:]:
    for n in [n for n in names if n.startswith(want) and n.endswith('.raw')]:
        m=re.match(r'(\d+)_(\w+?)_([0-9a-f]+)_(\d+)x(\d+)_(\w+)_(\d+)\.raw',n)
        if not m: continue
        w,h,f=int(m[4]),int(m[5]),m[6]; b=open(D+'/'+n,'rb').read(); px=[]
        for y in range(y0,min(y1,h)):
            for x in range(x0,min(x1,w)):
                i=y*w+x
                if f.startswith('B10G11'): v,=struct.unpack_from('<I',b,i*4); px.append((f11(v&2047,6),f11(v>>11&2047,6),f11(v>>22,5)))
                elif f.startswith('R16G16B16A16S'): px.append(struct.unpack_from('<3e',b,i*8))
                elif f.startswith('R8G8B8A8'): px.append(tuple(c/255 for c in b[i*4:i*4+3]))
                elif f.startswith('D32') or f=='R32Sfloat': v,=struct.unpack_from('<f',b,i*4); px.append((v,v,v))
                elif f.startswith('R16G16S'): v=struct.unpack_from('<2e',b,i*4); px.append((abs(v[0]),abs(v[1]),0))
                elif f.startswith('R8'): px.append((b[i]/255,)*3)
                else: break
        if not px: print('format',f); continue
        s=sorted(c for p in px[::5] for c in p if c==c); lo,hi=(s[len(s)//100],s[-1-len(s)//50]) if f.startswith(('D32','R32')) else (0,s[-1-len(s)//50]); hi=hi if hi>lo else lo+1
        im=Image.new('RGB',(min(x1,w)-x0,min(y1,h)-y0)); im.putdata([tuple(int(255*max(0,min(1,(c-lo)/(hi-lo)))**0.45) if c==c else 255 for c in p) for p in px])
        im=im.resize((im.width*sc,im.height*sc),Image.NEAREST); ImageDraw.Draw(im).text((3,3),'%s %s %s %s'%(m[1],m[2],m[3][-8:],f[:14]),fill=(255,255,0)); tiles.append(im)
c=min(len(tiles),4); W=max(t.width for t in tiles)+4; H=max(t.height for t in tiles)+4; S=Image.new('RGB',(W*c,H*((len(tiles)+c-1)//c)))
for i,t in enumerate(tiles): S.paste(t,(W*(i%c),H*(i//c)))
S.save(out); print(len(tiles),S.size)
