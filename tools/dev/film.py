"""film.py <file.rgb> <first> <count> <out.png> [cols]: contact sheet of the frames"""
import sys,subprocess
f,a,n,o=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]; c=int(sys.argv[5]) if len(sys.argv)>5 else 6
Z=160*90*3; d=open(f,'rb'); d.seek(a*Z); b=d.read(n*Z); n=len(b)//Z; rows=(n+c-1)//c
out=bytearray(160*c*90*rows*3)
for i in range(n):
    for y in range(90):
        p=((i//c*90+y)*160*c+(i%c)*160)*3; out[p:p+480]=b[i*Z+y*480:i*Z+y*480+480]
subprocess.run(['magick','ppm:-',o],input=b'P6 %d %d 255\n'%(160*c,90*rows)+bytes(out),check=True)
