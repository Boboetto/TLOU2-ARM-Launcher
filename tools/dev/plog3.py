"""plog3.py <folder> <bad frame>: passes and table words of the bad frame that differ from both neighbours"""
import sys,re,struct
from collections import defaultdict
D,n=sys.argv[1],int(sys.argv[2])
def load(k):
    t=open(f'{D}/{k:06}.txt').read().split('\n'); w=open(f'{D}/{k:06}.bin','rb').read()
    return t,struct.unpack('<%dI'%(len(w)//4),w)
F=[load(n-1),load(n),load(n+1)]
def ev(t):
    c=defaultdict(int); st=[]
    for l in t:
        if l.startswith('stage'): c['stage '+l.split()[1]]+=1
        elif l.startswith(('dispatch','draw')):
            p=l.split(); c[p[0]+' '+' '.join(x for x in p[1:] if x[0] in 'TWs' and ':' in x)]+=1
        else: c[re.sub(r'([0-9a-f]{8,})\+',lambda m:m[1][:-5]+'~+',l) if l.startswith(('write','copy','fill')) else l]+=1
    return c
E=[ev(f[0]) for f in F]
print('lines',[len(f[0]) for f in F])
k=0
for x in sorted(set().union(*E)):
    a,b,c=[e.get(x,0) for e in E]
    if b!=a and b!=c: print(a,b,c,x[:220]); k+=1
    if k>60: break
def stages(f):
    o=defaultdict(list)
    for l in f[0]:
        m=re.match(r'stage (\S+) words (\d+) at (\d+)',l)
        if m: o[m[1]].append(f[1][int(m[3]):int(m[3])+int(m[2])])
    return o
fl=lambda u: struct.unpack('<f',struct.pack('<I',u))[0]
A,B,C=[stages(f) for f in F]; k=0
for h in B:
    if not(len(A[h])==len(B[h])==len(C[h])): continue
    for i,(a,b,c) in enumerate(zip(A[h],B[h],C[h])):
        d=[]
        for j in range(min(len(a),len(b),len(c))):
            x,y,z=a[j],b[j],c[j]
            if y==x or y==z: continue
            fx,fy,fz=fl(x),fl(y),fl(z)
            ok=lambda v: v==v and (v==0 or 1e-6<abs(v)<1e7)
            if x==z: d.append(f'[{j}] {x:x}({fx:.3g})>{y:x}({fy:.3g})')
            elif ok(fx) and ok(fy) and ok(fz) and abs(fy-(fx+fz)/2)>0.3*max(abs(fx),abs(fz)) and abs(fx-fz)<0.1*max(abs(fx),abs(fz)): d.append(f'[{j}] {fx:.3g} {fy:.3g} {fz:.3g}')
        if d: print(h,i,' '.join(d[:12])); k+=1
    if k>80: break
