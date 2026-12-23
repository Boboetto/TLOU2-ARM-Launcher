# dof.py <dump dir> <out.png>: the passes of the depth of field of every recorded frame side by side (depth, focus, half focus, two tile maps), one row per frame; prints ranges
import sys,os,struct,re
from PIL import Image,ImageDraw
D,O=sys.argv[1:3]; W,H=320,180
def half(h):
    s=-1 if h&0x8000 else 1; e=h>>10&31; m=h&1023
    return s*(m/1024*2**-14 if e==0 else (1+m/1024)*2.0**(e-15) if e<31 else 65504)
def load(p):
    n=os.path.basename(p); w,h=map(int,re.search(r'_(\d+)x(\d+)_',n).groups()); b=open(p,'rb').read(); f=n.split(str(w)+'x'+str(h)+'_')[1]
    if f.startswith('R16G16B16A16S'): v=struct.unpack('<%dH'%(w*h*4),b[:w*h*8]); return w,h,[[half(v[i+c]) for i in range(0,w*h*4,4)] for c in range(4)]
    if f.startswith('R32G32B32A32'): v=struct.unpack('<%df'%(w*h*4),b[:w*h*16]); return w,h,[v[c::4] for c in range(4)]
    if f.startswith('R32G32S'): v=struct.unpack('<%df'%(w*h*2),b[:w*h*8]); return w,h,[v[c::2] for c in range(2)]
    if f.startswith('R16Sf'): return w,h,[[half(x) for x in struct.unpack('<%dH'%(w*h),b[:w*h*2])]]
    return w,h,[struct.unpack('<%df'%(w*h),b[:w*h*4])]
def pic(w,h,v,lo,hi):
    r=hi-lo or 1; im=Image.new('L',(w,h)); im.putdata([max(0,min(255,int((x-lo)/r*255))) if x==x else 255 for x in v]); return im.resize((W,H),Image.NEAREST)
dirs=['.']+sorted((d for d in os.listdir(D) if re.fullmatch(r'r\d+',d)),key=lambda d:int(d[1:])); rows=[]
for d in dirs:
    fs=sorted(os.listdir(os.path.join(D,d))); t=[f for f in fs if '_storage_' in f and '_80x45_R16G16B16A16' in f]
    if len(t)<2: print(d,'no tile maps'); continue
    a=int(t[0][:4]); pick=lambda q,x: next((f for f in fs if f.startswith('%04d_%s'%(q,x))),None)
    names=[pick(a-3,'sampled'),pick(a-3,'storage'),pick(a-2,'storage'),t[0],t[1]]; ims=[]; line=[]
    for k,n in enumerate(names):
        if not n: ims.append(Image.new('L',(W,H))); line.append('-'); continue
        w,h,c=load(os.path.join(D,d,n)); fin=[x for x in c[0] if x==x and abs(x)<1e30]; line.append('%s %.3g..%.3g mean %.3g'%(n[:4],min(fin),max(fin),sum(fin)/len(fin)))
        for q in range(len(c) if k>=3 else 1): v=c[q]; f=[x for x in v if x==x and abs(x)<1e30]; ims.append(pic(w,h,v,*((min(f),min(max(f),min(f)+60)) if k==0 else (-1,1) if k<3 else (0,1))))
    rows.append((d,ims)); print(d,' | '.join(line))
n=max(len(r[1]) for r in rows); S=Image.new('RGB',(n*(W+4),len(rows)*(H+4)),(90,0,0)); g=ImageDraw.Draw(S)
for y,(d,ims) in enumerate(rows):
    for x,im in enumerate(ims): S.paste(im.convert('RGB'),(x*(W+4),y*(H+4)))
    g.text((4,y*(H+4)+4),d,fill=(255,255,0))
S.save(O); print(S.size)
