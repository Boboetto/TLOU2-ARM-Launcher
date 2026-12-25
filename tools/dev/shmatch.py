"""shmatch.py <unpacked shaders dir> <shader cache>: which shaders of the archive have been translated already."""
import sys,os,glob,struct,collections
A=collections.defaultdict(list)
for d,_,fs in os.walk(sys.argv[1]):
    for n in fs:
        b=open(os.path.join(d,n),'rb').read(); i=b.find(b'OrbShdr')
        if i>=0: A[struct.unpack('<Q',b[i+16:i+24])[0]].append(n)
have={int(os.path.basename(x).split('_')[0],16) for x in glob.glob(sys.argv[2]+'/*.spv')}
k=[n for h in A if h in have for n in A[h]]; ext=lambda L: dict(collections.Counter(n.rsplit('.')[-1] for n in L))
allf=[n for v in A.values() for n in v]
neo=[n for n in allf if 'neo' in n.lower() or '4k' in n.lower()]
print('archive',len(A),'distinct;',ext(allf),'; for the PS4 Pro by name',len(neo))
print('cache',len(have),'distinct; found in the archive',len(have&set(A)),ext(k))
