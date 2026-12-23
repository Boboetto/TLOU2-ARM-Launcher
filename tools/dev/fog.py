# fog.py <folder> <frame> <count> <addr,...>: everything a frame does with some addresses, in order
import sys,re
d,a,n=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); A=sys.argv[4].split(',')
for f in range(a,a+n):
    try: L=open(f'{d}/{f:06d}.txt').read().split('\n')
    except OSError: print('== no',f); continue
    st='?'; print('==',f)
    for i,l in enumerate(L):
        if l.startswith('stage'): st=l.split()[1]; continue
        t=l.split()
        if not t: continue
        hit=[x for x in t[1:] if any(q in x for q in A)]
        if hit: print('%5d %-9s %-9s %s'%(i,t[0],st[-8:] if t[0] in('dispatch','draw') else '',' '.join(hit if t[0] in('dispatch','draw') else t[1:]))[:210])
