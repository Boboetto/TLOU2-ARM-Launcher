import sys,subprocess
f,a,n,o,x0,y0,w,h,z,c=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),sys.argv[4],*map(int,sys.argv[5:11])
Z=43200; d=open(f,'rb'); rows=(n+c-1)//c; out=bytearray(w*c*h*rows*3)
for i in range(n):
    d.seek((a+i)*Z); b=d.read(Z)
    for y in range(h):
        p=((i//c*h+y)*w*c+(i%c)*w)*3; q=((y0+y)*160+x0)*3; out[p:p+w*3]=b[q:q+w*3]
subprocess.run(['magick','ppm:-','-filter','point','-resize',f'{z}00%','-brightness-contrast','25x20',o],input=b'P6 %d %d 255\n'%(w*c,h*rows)+bytes(out),check=True)
