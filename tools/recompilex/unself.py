"""unself.py <self> <elf>: the ELF inside an unencrypted (fake signed) SELF"""
import struct,sys
d=open(sys.argv[1],'rb').read()
assert d[:4]==bytes.fromhex('4f153d1d'),d[:4].hex()
n=struct.unpack_from('<H',d,0x18)[0]; segs=[struct.unpack_from('<4Q',d,0x20+32*i) for i in range(n)]
e=0x20+32*n; assert d[e:e+4]==b'\x7fELF'
phoff=struct.unpack_from('<Q',d,e+0x20)[0]; phn=struct.unpack_from('<H',d,e+0x38)[0]
ph=[struct.unpack_from('<IIQQQQQQ',d,e+phoff+56*i) for i in range(phn)]
end=max([p[2]+p[5] for p in ph]+[phoff+56*phn]); out=bytearray(end)
out[:phoff+56*phn]=d[e:e+phoff+56*phn]
for f,o,c,u in segs:
    if not f&0x800: continue
    p=ph[f>>20&0xfff]; assert not f&0xa or c==u,('packed',hex(f))
    out[p[2]:p[2]+u]=d[o:o+u]
struct.pack_into('<QHHH',out,0x28,0,0,0,0) if False else None
open(sys.argv[2],'wb').write(out)
print(sys.argv[2],len(out)); [print(hex(p[0]),'flags',p[1],'off',hex(p[2]),'va',hex(p[3]),'file',hex(p[5]),'mem',hex(p[6])) for p in ph]
