# vol.py <folder> <frame> <count>: per frame, the 3D images each dispatch or draw touches
import sys,re
d,a,n=sys.argv[1],int(sys.argv[2]),int(sys.argv[3])
for f in range(a,a+n):
    try: L=open(f'{d}/{f:06d}.txt').read().split('\n')
    except OSError: continue
    st='?'; out=[]
    for i,l in enumerate(L):
        if l.startswith('stage'): st=l.split()[1]
        elif l.startswith(('dispatch','draw')):
            v=[t for t in l.split() if (m:=re.match(r'[a-z]*([0-9a-f]+):(\d+)x(\d+)x(\d+)',t)) and int(m[4])>1]
            if v: out.append(st[-8:]+' '+l.split()[0]+' '+' '.join(v))
    print('==',f,len(L)); print('\n'.join(out[:40]))
