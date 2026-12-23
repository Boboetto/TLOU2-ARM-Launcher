# over.py <frame record> <n-th frame> <start hex> <size hex>: every use of pictures and buffers in that guest range, in order
import sys,re
f,n,a,z=sys.argv[1],int(sys.argv[2]),int(sys.argv[3],16),int(sys.argv[4],16); e=a+z; k=0; p=''; last=None
bpp=lambda t:16 if 'R32G32B32A32' in t else 8 if t.startswith(('R16G16B16A16','R32G32')) or 'S8' in t else 1 if t.startswith('R8U') or t.startswith('R8S') else 2 if t.startswith(('R16S','R16U','R8G8U','D16')) else .5 if t.startswith(('BC1','Bc1','BC4','Bc4')) else 1 if t.startswith(('BC','Bc')) else 4
for l in open(f):
    if l.startswith('F begin'): k+=1
    if k!=n: continue
    m=re.match(r'F pass (\d+) (\S+ \S+)',l)
    if m: p=m[1]+' '+m[2]
    m=re.match(r'F   (\w+) 0x([0-9a-f]+) (\d+)x(\d+)x(\d+) layers (\d+) mips (\d+) (\S+) (.*)',l)
    if m:
        s=int(m[2],16); q=int(int(m[3])*int(m[4])*int(m[5])*int(m[6])*bpp(m[8]))
        if s<e and s+q>a: print(p,l.strip()[2:120])
    else:
        for w,s,q in re.findall(r'(\w+):0x([0-9a-f]+)\+0x([0-9a-f]+)',l):
            s=int(s,16); q=int(q,16)
            if s<e and s+q>a and q<0x4000000: print(p,w,hex(s),hex(q))
