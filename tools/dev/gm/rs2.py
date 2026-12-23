import sys,struct,subprocess
sys.path.insert(0,'work/s/gm')
from gmem import G
p=int(subprocess.run(['pgrep','-f','^[^ ]*/shadps4 -g '],capture_output=True,text=True).stdout.split()[0]); g=G(p)
q=lambda a:struct.unpack('<Q',g.read(a,8))[0]; f=lambda a:struct.unpack('<f',g.read(a,4))[0]; u=lambda a:struct.unpack('<I',g.read(a,4))[0]
fp=q(0x3b619c8); n=u(0x3407500); print('frame',n)
for k in range(n-4,n+2):
    a=fp+(k%18)*0x6c80; r=q(a+0x4078); c=q(a+0x4068)
    try: print(k,u(a),hex(r),hex(c),'fov %.3f'%f(c+0x36c),' '.join('%x=%.4g'%(o,f(r+o)) for o in range(0x1a80,0x1ab4,4)))
    except Exception as e: print(k,u(a),hex(r),hex(c),e)
