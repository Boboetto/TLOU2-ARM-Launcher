"""runs.py <frame record>: runs of draws into the same targets: draws, indices, samples passed (in screens of 1280x720)"""
import re,sys
cur=None; P=[]
for l in open(sys.argv[1],errors='replace'):
    m=re.match(r'F pass (\d+) (DRAW|CS) (\S+)(.*)',l)
    if m: cur={'n':int(m[1]),'k':m[2],'t':[],'s':0,'i':0}; P.append(cur); continue
    if not cur: continue
    t=l.split()
    if len(t)>1 and t[1]=='target': cur['t'].append((t[2],t[3]))
    elif 'samples passed:' in l: cur['s']+=int(re.search(r'passed: (\d+)',l)[1])
    elif len(t)>1 and t[1]=='state:':
        m=re.search(r'indices (\d+) instances (\d+)',l); cur['i']=int(m[1])*int(m[2]) if m else 0
runs=[]; last=None
for p in P:
    key='CS' if p['k']=='CS' else tuple(p['t'])
    if last!=key: runs.append([key,p['n'],0,0,0]); last=key
    r=runs[-1]; r[2]+=1; r[3]+=p['s']; r[4]+=p['i']
for k,n,c,s,i in runs:
    if k!='CS': print(f"{n:5d} {c:4d} draws {i/1e3:8.0f}k idx {s/921600:6.2f} screens  {len(k)} targets {k[0][1] if k else '-'} {' '.join(a[0][-8:] for a in k)}")
print('samples in all: %.1f screens, draws %d'%(sum(r[3] for r in runs)/921600,sum(r[2] for r in runs if r[0]!='CS')))
