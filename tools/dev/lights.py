"""lights.py <pass log folder> <frame> [other frame]: the lights that CS_DeferredLighting-8x8-basic reads (101 words each): kind, place, colour, reach, shadow map; with two frames, what differs"""
import sys,struct,re
D=sys.argv[1]
def f(x): return struct.unpack('<f',struct.pack('<I',x))[0]
def load(n):
    b=open(f'{D}/{n:06}.bin','rb').read(); W=struct.unpack(f'<{len(b)//4}I',b)
    L=open(f'{D}/{n:06}.txt').read().split('\n'); base=None
    for l in L:
        w=l.split()
        if len(w)>5 and w[0]=='stage' and w[1]=='0x54de6209112c98b4':
            c,at=int(w[3]),int(w[5])
            for i in range(at,at+c-3):
                if (W[i+1]>>16)&0x3fff==0x194: base,count=W[i]|(W[i+1]&0xffff)<<32,W[i+2]; break
            break
    if base is None: print(n,'no list of lights'); return {}
    got=[re.search(r'memory (\d+) at (\d+)',l) for l in L if l.startswith(f'reads {base:x} memory')]
    if not got: print(n,'list of lights not kept'); return {}
    c,at=int(got[-1][1]),int(got[-1][2]); print(n,f'{count} lights at {base:x}')
    return {k:W[at+k*101:at+k*101+101] for k in range(min(count,c//101))}
def show(k,r):
    F=[f(x) for x in r]
    sh=r[26] if r[26]<1000 else -1
    return f'{k:3} kind {r[8]&15} flags {r[8]:#x} at ({F[17]:.2f} {F[18]:.2f} {F[19]:.2f}) dir ({F[20]:.2f} {F[21]:.2f} {F[22]:.2f}) colour ({F[0]:.3g} {F[1]:.3g} {F[2]:.3g} {F[3]:.3g}) falloff ({F[12]:.3g} {F[13]:.3g} {F[14]:.3g} {F[15]:.3g} {F[16]:.3g}) map {sh}'
A=load(int(sys.argv[2]))
if len(sys.argv)==3:
    for k,r in A.items(): print(show(k,r))
    sys.exit()
B=load(int(sys.argv[3]))
key=lambda r:tuple(round(f(x),2) for x in r[17:23])
KA={key(r):(k,r) for k,r in A.items()}; KB={key(r):(k,r) for k,r in B.items()}
for q in KA:
    if q not in KB: print('only first ',show(*KA[q]))
for q in KB:
    if q not in KA: print('only second',show(*KB[q]))
for q in KA:
    if q in KB:
        a,b=KA[q],KB[q]; d=[i for i in range(101) if a[1][i]!=b[1][i]]
        if d: print('both',a[0],b[0],show(*a)[4:],'differs in',' '.join(f'[{i}] {f(a[1][i]):.4g}>{f(b[1][i]):.4g}' for i in d[:12]))
