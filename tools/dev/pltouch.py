"""pltouch.py <folder> <frame> [n]: everything that touches the targets of ApplyVolProbeBuffer in a frame, in order"""
import sys,re
N=dict(l.strip().split(' ',1) for l in open('work/s/shnames.txt'))
L=open(f'{sys.argv[1]}/{int(sys.argv[2]):06}.txt').read().split('\n')
i=next(k for k,l in enumerate(L) if l.startswith('stage 0xc03427471b57b60f')); j=i
while not L[j].startswith('draw'): j+=1
T=[int(x[1:].split(':')[0],16) for x in L[j].split()[1:] if x[0]=='T']
print('==',sys.argv[2],'apply at',j+1,[hex(t) for t in T])
T=T[:2]; size=0x220000; last=[];prev=None
def out(s):
    global prev
    k=re.sub(r'^\s*\d+','',s)
    if k!=prev: print(s)
    prev=k
for n,l in enumerate(L):
    w=l.split()
    if not w: continue
    if w[0]=='stage': last.append(w[1]); continue
    if w[0] in('dispatch','draw'):
        nm=' '.join(N.get(h,h)[:40] for h in last); last=[]; hit=[]
        for x in w[1:]:
            m=re.match(r'b([0-9a-f]+)\+([0-9a-f]+)(w?)',x)
            if m:
                s=int(m[1],16);e=s+int(m[2],16)
                for t,t0 in enumerate(T):
                    a=t0&0xffffffff | 0  # buffers are logged from the start of their area
                    a=t0-0x1300000000+0xb0000000 if False else (t0&0xfffffff)|0xb0000000
                    if s<a+size and e>a and e-s<0x4000000: hit.append(f'{"wW"[0] if m[3] else "r"}buf{t}')
            m=re.match(r'([TWs])([0-9a-f]+):(\d+x\d+)\S*?\.(\d+)$',x)
            if m:
                for t,a in enumerate(T):
                    if a<=int(m[2],16)<a+size: hit.append(m[1]+str(t)+('' if int(m[2],16)==a else f'+{int(m[2],16)-a:x}:{m[3]}.{m[4]}'))
        if hit: out(f'{n+1:7} {w[0]} {nm} {" ".join(dict.fromkeys(hit))}')
    else:
        for x in re.findall(r'\b13[0-9a-f]{8}\b',l):
            for t,a in enumerate(T):
                if a<=int(x,16)<a+size: out(f'{n+1:7} [{t}+{int(x,16)-a:x}] {l[:100]}')
