"""plstates.py <folder> <frames of state A, comma> <frames of state B, comma> [least colour targets, 0]
Constants that have one value in all frames of state A and another in all frames of state B, for the same mesh and programs."""
import sys,array,collections
D=sys.argv[1]; A=[int(x) for x in sys.argv[2].split(',')]; B=[int(x) for x in sys.argv[3].split(',')]; least=int(sys.argv[4]) if len(sys.argv)>4 else 0
def load(n):
    raw=open(f'{D}/{n:06}.bin','rb').read(); W=array.array('I'); W.frombytes(raw[:len(raw)//4*4])
    out={}; seen=collections.Counter(); st=[]; ind=''; mem=[]; k=0
    for l in open(f'{D}/{n:06}.txt'):
        w=l.split()
        if not w: continue
        if w[0]=='stage': st.append(w[1]); mem.append(('w'+w[1],int(w[5] if w[4]=='at' else w[-1]),int(w[3]),0)); continue
        if w[0]=='reads':
            mem.append(('r'+str(sum(1 for m in mem if m[0][0]=='r')),int(w[-1]),int(w[3]),int(w[1],16))); continue
        if w[0]=='indices': ind=' '.join(w[1:4]); continue
        if w[0] in('draw','dispatch'):
            T=[x for x in w if x[0]=='T' and ':' in x]; S=[x for x in w if x[0]=='s' and ':' in x]; B_=[x for x in w if x[0]=='b']
            if w[0]=='dispatch' or len(T)>=least:
                key=(w[0],tuple(st),ind); i=seen[key]; seen[key]+=1
                out[key+(i,)]=(k,mem,S,B_,T)
            if w[0]=='draw': k+=1
            st=[]; ind=''; mem=[]
    return out,W
FA=[load(n) for n in A]; FB=[load(n) for n in B]
keys=[k for k in FA[0][0] if all(k in f[0] for f in FA+FB)]
print(len(keys),'draws and dispatches are in all frames')
found=0
for k in keys:
    rows=[]
    ms=[f[0][k][1] for f in FA+FB]
    if len({len(m) for m in ms})!=1: continue
    for j in range(len(ms[0])):
        n=min(m[j][2] for m in ms)
        base=[m[j][1] for m in ms]; Ws=[f[1] for f in FA+FB]
        for i in range(n):
            v=[W[b+i] if b+i<len(W) else 0 for W,b in zip(Ws,base)]
            a=set(v[:len(A)]); b=set(v[len(A):])
            if len(a)==1 and len(b)==1 and a!=b: rows.append((ms[0][j][0],i,v[0],v[-1]))
    # images
    im=[f[0][k][2] for f in FA+FB]
    if len({len(x) for x in im})==1:
        for p in range(len(im[0])):
            a={x[p] for x in im[:len(A)]}; b={x[p] for x in im[len(A):]}
            if len(a)==1 and len(b)==1 and a!=b: rows.append(('image',p,a.pop(),b.pop()))
    if rows:
        found+=1
        if found<=60:
            print(k[0],FA[0][0][k][0],' '.join(k[1]),k[2],'#',k[3],len(FA[0][0][k][4]),'targets')
            import struct
            for r in rows[:14]:
                if r[0]=='image': print('     image',r[1],r[2],'>',r[3])
                else:
                    f=lambda u: f'{u:08x} ({struct.unpack("f",struct.pack("I",u))[0]:.5g})'
                    print('    ',r[0],'word',hex(r[1]),f(r[2]),'>',f(r[3]))
            if len(rows)>14: print('     ...',len(rows)-14,'more')
print(found,'with such constants')
