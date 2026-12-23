import sys,struct,subprocess
sys.path.insert(0,'work/s/gm')
from gmem import G
p=int(subprocess.run(['pgrep','-f','^[^ ]*/shadps4 -g '],capture_output=True,text=True).stdout.split()[0]); g=G(p)
q=lambda a:struct.unpack('<Q',g.read(a,8))[0]; u=lambda a:struct.unpack('<I',g.read(a,4))[0]
fp=q(0x3b619c8); n=u(0x3407500); r=q(fp+(n%18)*0x6c80+0x4078)
pat=g.read(r+0x1a84,0x28); print(pat.hex()); open('work/s/gm/settings.bin','wb').write(g.read(r,0x1b00))
for lo,hi,off,ino,name in g.maps:
    if lo<0x400000 or lo>=0x4800000: continue
    a=lo
    while a<hi:
        k=min(hi-a,0x400000)
        try: b=g.read(a,k)
        except Exception as e: print('no',hex(a),e); break
        i=b.find(pat)
        while i>=0: print('found',hex(a+i-0x1a84)); i=b.find(pat,i+1)
        a+=k
