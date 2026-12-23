"""imgs.py <out.png> <file.raw>...: contact sheet of dumped images (D32, D16, R32F, R8, B10G11R11, RGB10A2, RGBA8), half size, 4 a row"""
import sys,re,struct,subprocess,array,os
out=sys.argv[1]; tiles=[]
def f11(v): e=v>>6; m=v&63; return 0 if e==0 else (1+m/64)*2.0**(e-15) if e<31 else 99
def f10(v): e=v>>5; m=v&31; return 0 if e==0 else (1+m/32)*2.0**(e-15) if e<31 else 99
T11=[min(255,int(255*(min(1,f11(v)*1.6))**.45)) for v in range(2048)]; T10=[min(255,int(255*(min(1,f10(v)*1.6))**.45)) for v in range(1024)]
for p in sys.argv[2:]:
    m=re.search(r'_(\d+)x(\d+)_(\w+?)_\d+\.raw$',p); w,h,fmt=int(m[1]),int(m[2]),m[3]; b=open(p,'rb').read(); s=max(1,w//320); W,H=w//s,h//s; o=bytearray(W*H*3)
    if fmt.startswith('D32') or fmt=='R32Sfloat':
        a=array.array('f',b[:w*h*4]); px=[a[y*s*w+x*s] for y in range(H) for x in range(W)]
        real=sorted(v for v in px if v==v and v not in(0.0,1.0)); lo,hi=(real[len(real)//50],real[-len(real)//50-1]) if real else (0,1)
        for i,v in enumerate(px):
            c=0 if v==0 else 255 if v==1 else 30+int(200*max(0,min(1,(v-lo)/((hi-lo) or 1)))); o[i*3:i*3+3]=bytes((c,c,40 if v in(0.0,1.0) else c))
        print(os.path.basename(p),'covered %.1f%%'%(100*len(real)/len(px)),lo,hi)
    elif fmt in('B10G11R11UfloatPack32','A2B10G10R10UnormPack32','R8G8B8A8Unorm'):
        a=array.array('I',b[:w*h*4])
        for y in range(H):
            for x in range(W):
                v=a[y*s*w+x*s]; i=(y*W+x)*3
                o[i:i+3]=bytes((T11[v&2047],T11[v>>11&2047],T10[v>>22])) if fmt[0]=='B' else bytes((v>>2&255,v>>12&255,v>>22&255)) if fmt[0]=='A' else bytes((v&255,v>>8&255,v>>16&255))
    elif fmt.startswith('R8'):
        for y in range(H):
            for x in range(W): v=b[y*s*w+x*s]; i=(y*W+x)*3; o[i:i+3]=bytes((v,v,v))
    tiles.append((W,H,bytes(o)))
W,H=max(t[0] for t in tiles),max(t[1] for t in tiles); rows=(len(tiles)+3)//4; big=bytearray(W*4*H*rows*3)
for n,(w,h,o) in enumerate(tiles):
    for y in range(h): q=((n//4*H+y)*W*4+n%4*W)*3; big[q:q+w*3]=o[y*w*3:(y+1)*w*3]
subprocess.run(['magick','ppm:-',out],input=b'P6 %d %d 255\n'%(W*4,H*rows)+bytes(big),check=True)
