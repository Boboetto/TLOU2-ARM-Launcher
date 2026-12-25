"""plsten.py <folder> <frame...>: the stencil plane ApplyVolProbeBuffer reads (from its image descriptors) and everything that touches its memory in the frame"""
import sys,re,struct
N=dict(l.strip().split(' ',1) for l in open('work/s/shnames.txt'))
for n in sys.argv[2:]:
    p=f'{sys.argv[1]}/{int(n):06}'
    b=open(p+'.bin','rb').read();W=struct.unpack(f'<{len(b)//4}I',b)
    L=open(p+'.txt').read().split('\n')
    i=next(k for k,l in enumerate(L) if l.startswith('stage 0xc03427471b57b60f')); w=L[i].split(); v=W[int(w[5]):int(w[5])+int(w[3])]
    j=i
    while not L[j].startswith('draw'): j+=1
    im=[]
    for k in range(16,len(v)-3):
        if (v[k+2]&0x3fff)==959 and ((v[k+2]>>14)&0x3fff)==539 and (v[k+3]>>28)>=8: im.append((((v[k]|(v[k+1]&0x3f)<<32)<<8),(v[k+1]>>20)&0x3f,(v[k+1]>>26)&0xf))
    st=[a for a,f,nf in im if f==1][1:]
    print('==',n,'apply',j+1,' '.join(f'{a:x}:f{f}.{nf}' for a,f,nf in im))
    last=[]
    for q,l in enumerate(L):
        w=l.split()
        if not w: continue
        if w[0]=='stage': last.append(w[1]); continue
        hit=[]
        if w[0] in('dispatch','draw'):
            nm=' '.join(N.get(h,h)[:44] for h in last); last=[]
            for x in w[1:]:
                m=re.match(r'b([0-9a-f]+)\+([0-9a-f]+)(w?)',x)
                if m:
                    s=int(m[1],16);e=s+int(m[2],16)
                    for a in st:
                        c=a&0xffffffff
                        if s<c+0x80000 and e>c and e-s<0x2000000: hit.append(x)
                m=re.match(r'[TWs]([0-9a-f]+):(.*)',x)
                if m and any(a<=int(m[1],16)<a+0x7f800 for a in st): hit.append(x)
            if hit: print('  ',q+1,w[0],nm,' '.join(dict.fromkeys(hit)))
        elif any(a<=int(x,16)<a+0x7f800 for a in st for x in re.findall(r'\b13[0-9a-f]{8}\b',l)): print('  ',q+1,l[:120])
