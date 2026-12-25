"""plshadow.py <folder> <frame...>: per frame the shadow maps drawn: address, size, draws, clears, a fingerprint of the vertex programs; and the order in which the lighting binds them"""
import sys,re,struct,hashlib,collections
for n in sys.argv[2:]:
    p=f'{sys.argv[1]}/{int(n):06}'; L=open(p+'.txt').read().split('\n')
    b=open(p+'.bin','rb').read(); W=struct.unpack(f'<{len(b)//4}I',b)
    o=[];last=[];words=[]
    for l in L:
        w=l.split()
        if not w: continue
        if w[0]=='stage': last.append(w[1]); words.append(W[int(w[5]):int(w[5])+int(w[3])]); continue
        if w[0]=='clear' and len(w)>2 and w[1]=='depth' and '327' in w[2]: o.append(['clear '+w[2]+' L'+w[4],1,'']); continue
        if w[0] in('draw','dispatch'):
            t=[x for x in w[1:] if x[0]=='T' and x.endswith('.124')]
            if t:
                if o and o[-1][0]==t[0]: o[-1][1]+=1; o[-1][2]+=last[-1]
                else: o.append([t[0],1,last[-1]])
            if last==['0x0']: pass
            last=[];words=[]
    print('==',n)
    for t,c,v in o: print('  ',t,c,hashlib.md5(v.encode()).hexdigest()[:6] if v else '')
