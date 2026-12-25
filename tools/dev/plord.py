"""plord.py <folder> <frame>: order of a frame in short: runs of the same program, draws by target"""
import sys,re
D=sys.argv[1]; N=dict(l.strip().split(' ',1) for l in open('work/s/shnames.txt'))
o=[];last=[]
for i,l in enumerate(open(f'{D}/{int(sys.argv[2]):06}.txt')):
    w=l.split()
    if not w: continue
    if w[0]=='stage': last.append(w[1]); continue
    if w[0]=='dispatch': k='cs '+' '.join(N.get(h,h)[:46] for h in last); last=[]
    elif w[0]=='draw':
        t=[re.sub(r'^T[0-9a-f]+:','',x) for x in w[1:] if x[0]=='T' and ':' in x]; k='   draw '+' '.join(t)[:60]; last=[]
    elif w[0]=='clear' and 'depth' in l: k='   clear depth'
    else: continue
    if o and o[-1][0]==k: o[-1][1]+=1
    else: o.append([k,1,i+1])
for k,n,i in o: print(f'{i:6} {n:4} {k}')
