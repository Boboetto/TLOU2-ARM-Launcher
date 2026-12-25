"""plover.py <folder> <frame...>: what touches the memory of the light probes' textures between their computation and their use"""
import sys,re
N=dict(l.strip().split(' ',1) for l in open('work/s/shnames.txt'))
for n in map(int,sys.argv[2:]):
    L=open(f'{sys.argv[1]}/{n:06}.txt').read().split('\n')
    last=[];a=b=None;im=[]
    for i,l in enumerate(L):
        w=l.split()
        if not w: continue
        if w[0]=='stage': last.append(w[1])
        elif w[0] in('dispatch','draw'):
            nm=' '.join(N.get(h,h) for h in last)
            if 'VolProbeBufferWriteCache' in nm and a is None:
                a=i; im=[int(x[1:].split(':')[0],16) for x in w[1:] if x[0]=='W' and '256x6x2' in x]
            if 'ApplyVolProbe' in nm: b=i
            last=[]
    R=[(x,x+(0x8000 if k<7 else 0x4000)) for k,x in enumerate(im)]
    print('==',n,'lines',a,b,' '.join(hex(x) for x in im))
    last=[]
    for i in range(a+1,len(L)):
        l=L[i]; w=l.split()
        if not w: continue
        if w[0]=='stage': last.append(w[1]); continue
        hit=[]
        if w[0] in('dispatch','draw'):
            nm=' '.join(N.get(h,h)[:44] for h in last); last=[]
            for x in w[1:]:
                m=re.match(r'b([0-9a-f]+)\+([0-9a-f]+)(w?)',x)
                if m:
                    s=0x1300000000 if 0 else int(m[1],16); e=s+int(m[2],16)
                    for (p,q) in R:
                        for base in (0,0x1000000000,0x1300000000):
                            if s+base<q and e+base>p and e-s<0x8000000: hit.append(x)
                m=re.match(r'([TWs])([0-9a-f]+):(\S+)',x)
                if m and any(p<=int(m[2],16)<q for p,q in R) and '256x6x2' not in x: hit.append(x)
            if hit: print('  ',i+1,'after use' if i>b else 'BETWEEN',w[0],nm,hit[:4])
        else:
            for x in re.findall(r'\b13[0-9a-f]{8}\b',l):
                if any(p<=int(x,16)<q for p,q in R): print('  ',i+1,'after use' if i>b else 'BETWEEN',l[:110])
