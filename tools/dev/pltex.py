"""pltex.py <folder> <frame A> <frame B> [least colour targets, 3]: draws of both frames that take the same programs and the same mesh (vertex buffers) but other textures"""
import sys,re,collections
D,a,b=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); least=int(sys.argv[4]) if len(sys.argv)>4 else 3
def load(n):
    out=collections.defaultdict(list); st=[]; ind=''; k=0
    for l in open(f'{D}/{n:06}.txt'):
        w=l.split()
        if not w: continue
        if w[0]=='stage': st.append(w[1]); continue
        if w[0]=='indices': ind=' '.join(w[1:4]); continue
        if w[0]=='dispatch': st=[]; ind=''; continue
        if w[0]=='draw':
            T=[x for x in w if x[0]=='T' and ':' in x]; S=[x for x in w if x[0]=='s' and ':' in x]
            if len(T)>=least: out[(tuple(st),ind)].append((k,S))
            k+=1; st=[]; ind=''
    return out
A,B=load(a),load(b); same=diff=0
for key in A:
    if key in B:
        for (i,x),(j,y) in zip(A[key],B[key]):
            if x==y: same+=1; continue
            diff+=1; print(f'draws {i}/{j}',' '.join(key[0]),key[1])
            for p,(u,v) in enumerate(zip(x,y)):
                if u!=v: print('    place',p,u,'>',v)
print(len(A),len(B),'kinds; draws with the same textures',same,', with others',diff,'; only in A',sum(k not in B for k in A),'only in B',sum(k not in A for k in B))
