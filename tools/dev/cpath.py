# cpath.py <name> <from ms> <len ms> [columns]: who runs when, from cpath.sh (times relative to the timeline's begin)
import sys,re,collections,bisect
n=sys.argv[1]; T0=float(sys.argv[2]); LN=float(sys.argv[3]); C=int(sys.argv[4]) if len(sys.argv)>4 else 150
base=None; tl=[]; tn={}
for l in open('/var/tmp/%s.tl'%n,errors='replace'):
    m=re.search(r'\[tl0\] ([\d.]+)',l)
    if m: base=float(m[1]); tl=[]; continue
    m=re.search(r'\[tln\] (\d+) (.*)',l)
    if m: tn[int(m[1])]=m[2].strip(); continue
    m=re.search(r'\[tl\] ([\d.]+) (\d+) (.*) (0x[0-9a-f]+)$',l)
    if m: tl.append((float(m[1]),int(m[2]),m[3],int(m[4],16)))
tl.sort()
run=collections.defaultdict(list); on={}; S=[]; W=[]; cur=None
for l in open('/var/tmp/%s.scr'%n,errors='replace'):
    m=re.match(r'\s*(\S.*?) +(\d+) +\[(\d+)\] +(\d+\.\d+): +(.*)',l)
    if m:
        t=float(m[4])*1000-base; th=int(m[2]); tn.setdefault(th,m[1]); e=m[5]; cur=None
        if 'SWITCH IN' in e: on[th]=(t,int(m[3]))
        elif 'SWITCH OUT' in e:
            a=on.pop(th,None)
            if a: run[th].append((a[0],t,a[1],'preempt' in e))
        elif e.startswith('mem:'): W.append((t,th,e.split()[0],[])); cur=W[-1][3]
        else: S.append((t,th,int(m[3]),[])); cur=S[-1][3]
    elif cur is not None and l.strip():
        p=l.strip().split(' ',1); cur.append(p[1] if len(p)>1 else p[0])
for th,a in on.items(): run[th].append((a[0],1e9,a[1],False))
def states(th):
    out=[' ']*C; st=LN/C; r=sorted(run[th]); share=[[0,0] for _ in range(C)]
    for i,(a,b,c,p) in enumerate(r):
        nx=r[i+1][0] if i+1<len(r) else b
        for k,(x,y) in enumerate(((a,b),(b,nx if p else b))):
            i0=max(0,int((x-T0)/st)); i1=min(C-1,int((y-T0)/st))
            for j in range(i0,i1+1):
                o=min(y,T0+(j+1)*st)-max(x,T0+j*st)
                if o>0: share[j][k]+=o
    return ''.join('#' if s[0]>st*.5 else '+' if s[0]>st*.15 else '-' if s[1]>st*.4 else '.' for s in share)
def segs(a,b):
    s=[]; op=None
    for t,_,e,v in tl:
        if e==a and op is None: op=t
        elif e==b and op is not None: s.append((op,t)); op=None
    return s
def bar(ss,ch):
    st=LN/C; o=['.']*C
    for x,y in ss:
        for j in range(max(0,int((x-T0)/st)),min(C-1,int((y-T0)/st))+1): o[j]=ch
    return ''.join(o)
def marks(name):
    st=LN/C; o=['.']*C
    for t,_,e,_ in tl:
        if e==name and T0<=t<T0+LN: j=int((t-T0)/st); o[j]='|' if o[j]=='.' else '*'
    return ''.join(o)
if __name__=='__main__':
    sub={v:t for t,_,e,v in tl if e=='in the queue'}; done={v:t for t,_,e,v in tl if e=='gpu finished'}
    g=[]; last=0
    for k in sorted(done):
        if k in sub: a=max(sub[k],last); g.append((a,done[k])); last=done[k]
    P=lambda n,s: print('%-22s %s'%(n[:22],s))
    P('ms','%-*s%s'%(C-8,round(T0,1),round(T0+LN,1)))
    P('GPU works',bar(g,'#')); P('decoder at a label',bar(segs('label wait','label there'),'w')); P('decoder without work',bar(segs('cp idle','cp wakes'),'i'))
    for e in ('game: submit','game: submit done, waits','decoded flip','drawn flip','flip queued','fence irq','fence','eq woke'): P(e,marks(e))
    tot={th:sum(max(0,min(b,T0+LN)-max(a,T0)) for a,b,_,_ in r) for th,r in run.items()}
    for th in sorted(tot,key=lambda x:(tn[x].split(':')[-1] if tn[x].startswith('shadPS4') else 'A'+tn[x],-tot[x])):
        if tot[th]>LN*.02: P('%s %d'%(tn[th].replace('shadPS4:',':')[:15],th%100000),states(th)+' %4.1f'%tot[th])
    for t,th,e,c in W:
        if T0<=t<T0+LN: print('%.2f write %s by %s: %s'%(t,e,tn[th],' < '.join(x[:60] for x in c[:4])))
