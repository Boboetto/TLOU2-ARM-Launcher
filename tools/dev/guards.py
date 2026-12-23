"""guards.py <spirv text> <name part,...>: for each use of a value or buffer with such a name, the conditions of the branches it lies behind"""
import sys,re
L=open(sys.argv[1]).read().split('\n'); want=sys.argv[2].split(',')
D={}; B={}; cur=None; order=[]
for i,l in enumerate(L):
    m=re.match(r'\s*(%\S+) = (Op\w+)(.*)',l)
    if m:
        D[m[1]]=(m[2],m[3].split(),i)
        if m[2]=='OpLabel': cur=m[1]; B[cur]=dict(ins=[],succ=[],cond=None); order.append(cur); continue
    if cur is None: continue
    s=l.split()
    if not s: continue
    B[cur]['ins'].append(l)
    if s[0]=='OpBranch': B[cur]['succ']=[s[1]]; cur=None
    elif s[0]=='OpBranchConditional': B[cur]['succ']=s[2:4]; B[cur]['cond']=s[1]; cur=None
    elif s[0] in('OpReturn','OpKill','OpUnreachable','OpTerminateInvocation'): cur=None
P={b:[] for b in B}
for b in B:
    for s in B[b]['succ']: P[s].append(b)
idx={b:i for i,b in enumerate(order)}; idom={order[0]:order[0]}
ch=True
def inter(a,b):
    while a!=b:
        while idx[a]>idx[b]: a=idom[a]
        while idx[b]>idx[a]: b=idom[b]
    return a
while ch:
    ch=False
    for b in order[1:]:
        ps=[p for p in P[b] if p in idom]
        if not ps: continue
        d=ps[0]
        for p in ps[1:]: d=inter(d,p)
        if idom.get(b)!=d: idom[b]=d; ch=True
def ex(v,n=0):
    if v not in D: return v
    o,a,_=D[v]
    if o in('OpConstant','OpConstantTrue','OpConstantFalse','OpVariable','OpUndef') or n>7: return v
    if o=='OpPhi': return 'phi('+', '.join(ex(x,n+4) for x in a[1::2][:3])+')'
    return o[2:]+'('+', '.join(ex(x,n+1) for x in a[1:] if x.startswith('%'))+')'
res={}
for b in order:
    for l in B[b]['ins']:
        for w in want:
            if re.search(r'%'+re.escape(w)+r'(\b|_)',l) and not re.match(r'\s*%'+re.escape(w)+r'\S* =',l):
                g=[]; x=b
                while idom.get(x,x)!=x:
                    d=idom[x]
                    if len(P[x])==1 and B[P[x][0]]['cond']:
                        p=P[x][0]; g.append(('' if B[p]['succ'][0]==x else 'NOT ')+ex(B[p]['cond'])[:230])
                    x=d
                res.setdefault(w,{}).setdefault(tuple(g),[]).append(l.strip()[:80])
for w in res:
    print('=====',w)
    for g,u in res[w].items():
        print(f'  {len(u)} uses, first: {u[0]}')
        for c in g[:4]: print('     behind:',c)
