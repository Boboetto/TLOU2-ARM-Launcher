"""plkept.py <folder> <pass hash> <out.png> <frame...>: the images a pass read and wrote (SHADPS4_PASS_IMAGES), one row per frame, inputs in the order they were bound; prints means and what differs"""
import sys,os,re,struct,glob
from PIL import Image,ImageDraw
folder,h,out=sys.argv[1:4];frames=[int(x) for x in sys.argv[4:]]
W,H=240,135
def f11(v,m):
    e=v>>m;f=v&((1<<m)-1)
    return 0.0 if e==0 else (1e9 if e==31 else (1+f/(1<<m))*2.0**(e-15))
def half(v):
    e=(v>>10)&31;f=v&1023;s=-1 if v>>15 else 1
    return s*((f/1024)*2.0**-14 if e==0 else (1e9 if e==31 else (1+f/1024)*2.0**(e-15)))
def tone(x): 
    x=max(0.0,x); return int(255*(x/(1+x))**.45)
def texel(d,o,f):
    if f==122:
        v=struct.unpack_from('<I',d,o)[0]; return tuple(tone(c) for c in (f11(v&0x7ff,6),f11((v>>11)&0x7ff,6),f11(v>>22,5)))
    if f in(95,91): v=struct.unpack_from('<4H',d,o); return tuple(x>>8 for x in v[:3])
    if f==97: return tuple(tone(half(x)) for x in struct.unpack_from('<4H',d,o)[:3])
    if f in(13,9,127): v=d[o]; return (v*37&255,v*91&255,v) if f!=9 else (v,v,v)
    if f==130: v=struct.unpack_from('<f',d,o)[0]; v=int(255*min(1,max(0,v*30))); return (v,v,v)
    if f in(37,43,38,41): return (d[o],d[o+1],d[o+2])
    if f==76: v=half(struct.unpack_from('<H',d,o)[0]);v=tone(v);return(v,v,v)
    return (d[o],d[o],d[o])
rows=[]
for n in frames:
    fs=[]
    for p in glob.glob(f'{folder}/{n:06}.{h}_*'):
        m=re.search(r'_([TWs])_([0-9a-f]+)_(\d+)x(\d+)x(\d+)\.(\d+)$',p)
        if m: fs.append((os.stat(p).st_mtime_ns,p,m))
        else:
            print(n,os.path.basename(p)[len(h)+7:],os.path.getsize(p))
    fs.sort(); rows.append((n,fs))
S=Image.new('RGB',(W*max(len(r[1]) for r in rows),H*len(rows)));dr=ImageDraw.Draw(S)
for y,(n,fs) in enumerate(rows):
    for x,(_,p,m) in enumerate(fs):
        d=open(p,'rb').read();w,hh,dd,f=int(m[3]),int(m[4]),int(m[5]),int(m[6]);b=len(d)//(w*hh*dd)
        im=Image.new('RGB',(W,H));px=im.load();tot=[0,0,0]
        for j in range(H):
            for i in range(W):
                t=texel(d,(j*hh//H*w+i*w//W)*b,f);px[i,j]=t
                for c in range(3):tot[c]+=t[c]
        S.paste(im,(x*W,y*H));dr.text((x*W+2,y*H+2),f'{n} {m[1]} {m[2][-7:]} .{f}',fill=(255,255,0))
        print(n,x,m[1],m[2],f'{w}x{hh}x{dd}.{f}','mean',*[round(t/(W*H),1) for t in tot],'zero',round(d[::max(1,b)].count(0)/(w*hh*dd),3))
S.save(out)
