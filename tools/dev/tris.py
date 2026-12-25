# tris.py <index dump folder> [frame]: which index buffers send the triangles of a frame (SHADPS4_INDEX_DUMP)
import sys,re,collections
f=int(sys.argv[2]) if len(sys.argv)>2 else 1; P=collections.defaultdict(lambda:[0,0,0]); M=collections.defaultdict(lambda:[0,0,0,set(),0,0]); total=0
for l in open(sys.argv[1]+"/draws.txt"):
    w=l.split()
    if w[0]=="V": continue
    if int(w[0])!=f or w[5]!='4': continue
    n,i=int(w[9]),int(w[11])
    if n>4000000 or i>100000: continue
    t=n*i//3; total+=t; p=P[w[3]]; p[0]+=1; p[1]+=t; p[2]+=(t==0)
    m=M[(w[6],w[13],n)]; m[0]+=1; m[1]+=t; m[3].add(w[3]); m[4]=max(m[4],i); m[5]=w[1]
print("triangles",total)
for k,v in sorted(P.items(),key=lambda x:-x[1][1])[:9]: print(k,"draws",v[0],"empty",v[2],"triangles",v[1])
s=sorted(M.items(),key=lambda x:-x[1][1]); c=0
print("distinct meshes",sum(1 for _,v in s if v[1]))
for q in (10,30,100,300): print("first",q,"meshes: %.0f %%"%(100*sum(v[1] for _,v in s[:q])/total))
for k,v in s[:32]: print(k[0],"tri/inst",k[2]//3,"draws",v[0],"max inst",v[4],"total",v[1],"vs",v[5],",".join(sorted(v[3])))
b=collections.Counter()
for k,v in s:
    n=k[2]//3; b["<100" if n<100 else "<500" if n<500 else "<2000" if n<2000 else "<8000" if n<8000 else "8000+"]+=v[1]
print("by size of the mesh",dict(b))
