# fogw.py <folder> <frame> <count> <shader ends,...>: words of a shader's tables that come back after 6 frames, not after 2
import sys,re,struct,collections
d,a,n=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); S=sys.argv[4].split(',')
def load(f):
    L=open(f'{d}/{f:06d}.txt').read().split('\n'); W=open(f'{d}/{f:06d}.bin','rb').read(); r=collections.defaultdict(list); full={}
    for i,l in enumerate(L):
        m=re.match(r'stage 0x([0-9a-f]+) words (\d+) at (\d+)',l)
        if not m: continue
        h=m[1][-8:]; w=struct.unpack_from('<%dI'%int(m[2]),W,int(m[3])*4); r[h].append((w,L[i+1:i+14]))
    return r
F={}
for f in range(a,a+n):
    try: F[f]=load(f)
    except OSError: pass
print('frames',list(F))
fl=lambda x: '%08x/%.4g'%(x,struct.unpack('<f',struct.pack('<I',x))[0])
for s in S:
    fr=[f for f in F if s in F[f]]
    if not fr: print(s,'absent'); continue
    k=min(len(F[f][s]) for f in fr); print('##',s,'times',[len(F[f][s]) for f in fr][:8])
    for j in range(min(k,2)):
        W={f:F[f][s][j][0] for f in fr}; m=min(len(w) for w in W.values())
        ch=[i for i in range(m) if len({W[f][i] for f in fr})>1]
        print(' use',j,'words',m,'changing',len(ch))
        for i in ch[:70]:
            print('  w%d'%i,' '.join(fl(W[f][i]) for f in fr[:7]))
        rd=[l for l in F[fr[0]][s][j][1] if l.startswith(('reads','dispatch'))][:6]; print('   ',' | '.join(rd)[:500])
