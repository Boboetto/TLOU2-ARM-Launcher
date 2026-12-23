import sys; sys.argv=['x','none']; sys.path.insert(0,'work/s/gm')
from live import *
print('flip counter frame',u(0x3407500))
fp=q(0x3b619c8)
for n in range(18):
    b=fp+n*0x6c80
    t=struct.unpack('<7Q',g.read(b+0x1cc8,56)); fr=u(b)
    print(n,fr,[hex(x) for x in t], 'cd0',hex(q(b+0x1cd0)))
