# big.py <film.rgb> <out.ppm> <frame> [...]: chosen frames, three times larger, side by side (3 per row)
import sys
f=open(sys.argv[1],'rb'); fr=[int(a) for a in sys.argv[3:]]; Z=3; C=3
W,H=160*Z*C,90*Z*((len(fr)+C-1)//C); o=bytearray(W*H*3)
for k,n in enumerate(fr):
    f.seek(n*43200); d=f.read(43200); X=k%C*160*Z; Y=k//C*90*Z
    for y in range(90):
        r=b''.join(bytes(min(255,int(c*1.8)) for c in d[(y*160+x)*3:(y*160+x)*3+3])*Z for x in range(160))
        for z in range(Z):
            p=((Y+y*Z+z)*W+X)*3; o[p:p+len(r)]=r
open(sys.argv[2],'wb').write(b'P6 %d %d 255\n'%(W,H)+o)
