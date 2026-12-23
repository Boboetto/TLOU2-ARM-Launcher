"""hotsym.py <hot.pkl> <nm output> [n]: self cost per function of shadps4 and the hottest 32-byte blocks in it"""
import pickle,sys,bisect,collections
c,t=pickle.load(open(sys.argv[1],"rb")); n=int(sys.argv[3]) if len(sys.argv)>3 else 35
A=[];N=[]
for l in open(sys.argv[2],errors="replace"):
    p=l.rstrip("\n").split(" ",2)
    if len(p)==3: A.append(int(p[0],16)); N.append(p[2])
f=collections.Counter(); b=collections.defaultdict(collections.Counter)
for k,v in c.items():
    if not 0<=k<0x5000000: continue
    i=bisect.bisect_right(A,k)-1
    f[i]+=v; b[i][k&~31]+=v
for i,v in f.most_common(n):
    print(f"{100*v/t:5.2f}% {N[i][:95]}  "+" ".join(f"{hex(a)}:{100*x/t:.2f}" for a,x in b[i].most_common(4)))
