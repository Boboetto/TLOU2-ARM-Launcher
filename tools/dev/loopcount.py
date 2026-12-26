#!/usr/bin/env python3
"""loopcount.py <frame.txt of a pass recording>: loops of every shader of the frame whose number of turns is a word of the flattened constants: that number, with the size of the element it steps through."""
import sys,struct,re,glob,os,collections
D=os.path.expanduser('~/.local/share/shadPS4/cache/CUSA10249-arm64/'); F=sys.argv[1]
W=open(F[:-3]+'bin','rb').read(); W=struct.unpack(f'<{len(W)//4}I',W)
def scan(f):
    w=open(f,'rb').read(); w=struct.unpack(f'<{len(w)//4}I',w); i=5; flat=0; const={}; acc={}; load={}; ins=[]
    while i<len(w):
        o=w[i]&0xffff; c=w[i]>>16
        if o==5 and bytes(struct.pack(f'<{c-2}I',*w[i+2:i+c])).split(b'\0')[0]==b'srt_flatbuf': flat=w[i+1]
        elif o==43: const[w[i+2]]=w[i+3]
        elif o==65 and w[i+3]==flat and c==6: acc[w[i+2]]=w[i+5]
        elif o==61 and w[i+3] in acc: load[w[i+2]]=acc[w[i+3]]
        ins.append((o,i,c)); i+=c
    r=[]
    for k,(o,i,c) in enumerate(ins):
        if o!=246: continue
        merge=w[i+1]; b=None; idx=None; el=set(); inner=n=0
        for o2,j,c2 in ins[k+1:]:
            if o2==248 and w[j+1]==merge: break
            n+=1
            if o2==246: inner+=1
            if o2==176 and b is None and w[j+4] in load: b=const.get(load[w[j+4]]); idx=w[j+3]
            if o2==132 and idx and w[j+3]==idx and w[j+4] in const: el.add(const[w[j+4]])
        if b is not None: r.append((b,tuple(sorted(el)),inner,n))
    return r
memo={}; out=collections.Counter()
for l in open(F):
    m=re.match(r'stage 0x([0-9a-f]+) words (\d+) at (\d+)',l)
    if not m: continue
    h=m[1]
    if h not in memo:
        fs=glob.glob(D+'0x'+h.rjust(16,'0')+'_*.spv'); memo[h]=scan(fs[0]) if fs else []
    for b,el,inner,n in memo[h]:
        if b<int(m[2]): out[(h,b,el,inner,n,W[int(m[3])+b])]+=1
rows=sorted(out.items(),key=lambda t:-t[0][5]*t[0][4]*t[1])
print('shader word element inner-loops instructions turns | draws')
for k,v in rows[:int(sys.argv[2]) if len(sys.argv)>2 else 40]: print(*k,'|',v)
