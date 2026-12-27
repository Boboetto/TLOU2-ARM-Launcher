"""profopt.py <0P.save> [option=value...]: options in the unencrypted profile of The Last of Us Part II (download0/users/1000/savedata/0P.save): 171 keys (FNV-1a 64 of the name) at 0xb48, 8 bytes of value each at 0x10a0; there is no checksum. Without option=value: prints those that are not 0. Keeps the old file as <file>.before"""
import sys,struct,shutil,os
def fnv(s):
    x=0xcbf29ce484222325
    for c in s.encode(): x=((x^c)*0x100000001b3)&0xffffffffffffffff
    return x
p=sys.argv[1]; b=bytearray(open(p,'rb').read())
assert len(b)==30088 and b[0x10:0x19]==b'The Last ','not a profile'
at={struct.unpack_from('<Q',b,0xb48+i*8)[0]:0x10a0+i*8 for i in range(171)}
if len(sys.argv)==2:
    for k,o in at.items():
        v=struct.unpack_from('<Q',b,o)[0]
        if v: print(hex(k),hex(o),v)
    sys.exit()
for a in sys.argv[2:]:
    n,v=a.split('='); o=at[fnv(n)]; print(n,struct.unpack_from('<Q',b,o)[0],'->',v); struct.pack_into('<Q',b,o,int(v))
if not os.path.exists(p+'.before'): shutil.copy2(p,p+'.before')
open(p,'wb').write(b)
