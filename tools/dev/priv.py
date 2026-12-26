#!/usr/bin/env python3
"""priv.py <in.spv> <out.spv> [bar]: shared memory in which each thread only has words of its own becomes plain variables (or, with bar, only loses its barriers)"""
import struct,sys
b=open(sys.argv[1],'rb').read(); w=struct.unpack(f'<{len(b)//4}I',b); only=len(sys.argv)>3
i=5; I=[]
while i<len(w): I.append((w[i]&0xffff,w[i+1:i+(w[i]>>16)])); i+=w[i]>>16
C={a[1]:a[2] for o,a in I if o==43 and len(a)==3}; D={a[1]:(o,a[2:]) for o,a in I if o in(65,128,194,196,199,205)}
var=[a[1] for o,a in I if o==59 and a[2]==4]; u32=next(a[0] for o,a in I if o==21 and a[1:]==(32,0)); assert len(var)==1
def slot(v):
    o,a=D[v]; assert o==194 and C[a[1]]==2; x=a[0]; c=0
    o,a=D[x]
    if o==128 and a[1] in C: c=C[a[1]]; o,a=D[a[0]]
    assert o==196 and C[a[1]]==2 and D[a[0]][0]==128 and all(D[y][0]==205 for y in D[a[0]][1]) and c%256==0
    return c//256
ac={a[1]:slot(a[3]) for o,a in I if o==65 and a[2]==var[0]}
n=w[3]; fp=next((a[0] for o,a in I if o==32 and a[1]==7 and a[2]==u32),None); new=[]
out=list(w[:5]); 
def emit(o,a): out.append((len(a)+1)<<16|o); out.extend(a)
if only:
    for o,a in I:
        if o!=225: emit(o,a)
else:
    slots=sorted(set(ac.values())); ids={}
    if fp is None: fp=n; n+=1; new=[(32,(fp,7,u32))]
    for s in slots: ids[s]=n; n+=1
    infn=False; done=False
    for o,a in I:
        if o==54 and new: 
            for x in new: emit(*x)
            new=[]
        if o==54: infn=True
        if o==225 or (o==65 and a[1] in ac): continue
        if o in(61,62):
            if o==61 and a[2] in ac: a=a[:2]+(ids[ac[a[2]]],)
            if o==62 and a[0] in ac: a=(ids[ac[a[0]]],)+a[1:2]
        emit(o,a)
        if o==248 and infn and not done:
            # variables only in the function that uses them: the last one with accesses
            pass
    out[3]=n
    # put the variables behind the first label of the function that uses them
    k=5; f=None; lab=None; best=None
    while k<len(out):
        o=out[k]&0xffff; c=out[k]>>16
        if o==54: lab=None
        if o==248 and lab is None: lab=k+c
        if (o==61 and out[k+3] in ids.values()) or (o==62 and out[k+1] in ids.values()): best=lab; break
        k+=c
    v=[]
    for s in slots: v+=[4<<16|59,fp,ids[s],7]
    out[best:best]=v
    print(len(slots),'words per thread,',len(ac),'accesses')
open(sys.argv[2],'wb').write(struct.pack(f'<{len(out)}I',*out))
