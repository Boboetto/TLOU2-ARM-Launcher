# sumf.py <folder> <frame>...: per frame, how often each kind of line occurs
import sys,re,collections
D=sys.argv[1]; C=[]
for n in sys.argv[2:]:
    c=collections.Counter()
    for l in open(f'{D}/{int(n):06}.txt'):
        w=l.split()
        if not w: continue
        k=w[0]
        if k in('stage','draw','dispatch'):
            k=' '.join(w[:2]) if k!='stage' else 'stage '+w[1]
            if w[0] in('draw','dispatch'): k=w[0]
        c[k]+=1
    C.append(c)
keys=set().union(*C)
for k in sorted(keys):
    v=[c[k] for c in C]
    if len(set(v))>1 or not k.startswith('stage'): print(k,*v)
