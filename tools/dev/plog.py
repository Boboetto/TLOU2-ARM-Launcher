"""plog.py <folder> <frame a> <frame b>: what the two frames did differently (addresses of per-frame memory folded)"""
import sys,re,difflib
D,a,b=sys.argv[1:4]
def load(n):
    t=open(f'{D}/{int(n):06}.txt').read().split('\n'); o=[]
    for l in t:
        l=re.sub(r' at \d+$','',l); l=re.sub(r'\bb[0-9a-f]+\+','b+',l); o.append(l)
    return o
x,y=load(a),load(b); print(len(x),len(y))
n=0
for l in difflib.unified_diff(x,y,lineterm='',n=0):
    print(l[:230]); n+=1
    if n>int(sys.argv[4] if len(sys.argv)>4 else 120): break
