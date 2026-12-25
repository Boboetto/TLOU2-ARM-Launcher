"""plseq.py <folder> <frame A> <frame B>: order of the programs of two frames side by side (difflib), only what differs, with 4 lines around"""
import sys,re,difflib
D=sys.argv[1]; N=dict(l.strip().split(' ',1) for l in open('work/s/shnames.txt'))
def load(k):
    o=[];last=[]
    for l in open(f'{D}/{int(k):06}.txt'):
        w=l.split()
        if not w: continue
        if w[0]=='stage': last.append(w[1])
        elif w[0]=='dispatch':
            o.append('cs '+' '.join(last)+' '+' '.join(N.get(h,'')[:40] for h in last)+' | '+' '.join(re.sub(r'[0-9a-f]+(:|\+)','~\\1',x,count=1) for x in w[1:])[:150]); last=[]
        elif w[0]=='draw': last=[]
    return o
A,B=load(sys.argv[2]),load(sys.argv[3])
for l in difflib.unified_diff(A,B,lineterm='',n=int(sys.argv[4]) if len(sys.argv)>4 else 3): print(l[:260])
