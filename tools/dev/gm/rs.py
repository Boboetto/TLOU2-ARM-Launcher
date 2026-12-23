import sys,struct,subprocess
sys.path.insert(0,'work/s/gm')
from gmem import G
p=int(subprocess.run(['pgrep','-f','^[^ ]*/shadps4 -g '],capture_output=True,text=True).stdout.split()[0]); g=G(p)
q=lambda a:struct.unpack('<Q',g.read(a,8))[0]; f=lambda a:struct.unpack('<f',g.read(a,4))[0]
fp=q(0x3b619c8); print('frame params',hex(fp))
for i in (3,4):
    a=fp+i*0x6c80; r=q(a+0x4078); c=q(a+0x4068); print(i,'settings',hex(r),'camera',hex(c), 'fov factor',f(c+0x36c) if c else None)
    if r: print(' '.join('%x=%.4g'%(o,f(r+o)) for o in range(0x1a60,0x1ae0,4)),'177c=%d'%struct.unpack('<I',g.read(r+0x177c,4))[0])
