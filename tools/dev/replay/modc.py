# modc.py <call> <name> k=v...: the same call with other constants
import os,struct,sys; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from sn import load
p=f'/var/tmp/ropesnap/0x05e2578291cc5aae_{sys.argv[1]}.snap'; b=bytearray(open(p,'rb').read()); u=struct.unpack_from('<16I',b,8); a=u[0]|u[1]<<32
o=104
while o+24<=len(b):
    k,ad,s=struct.unpack_from('<QQQ',b,o); o+=24
    if k==0 and ad==a&~4095:
        for x in sys.argv[3:]: i,v=x.split('='); struct.pack_into('<I',b,o+(a&4095)+4*int(i),int(v))
    o+=s
open(f'/var/tmp/ropesnap/m/{sys.argv[2]}.snap','wb').write(b)
