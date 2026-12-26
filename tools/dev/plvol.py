# Volumes that a pass reads: who wrote them last in the frame, and what happened to them since.
# plvol.py <folder> <pass hash> <size, e.g. 256x6x2> <frames...>
import re,sys
d,h,size=sys.argv[1:4]
N=dict(l.strip().split(' ',1) for l in open('work/s/shnames.txt'))
for n in map(int,sys.argv[4:]):
    L=open(f'{d}/{n:06}.txt').read().split('\n'); st=[]; W={}; seen=0; E={}
    print('==',n)
    for i,l in enumerate(L,1):
        if l.startswith('stage'): st.append(l.split()[1]); continue
        m=re.match(r'(new|delete|upload|clear|kept)\D*? (?:image )?([0-9a-f]{9,10}) (\S+) (.*)',l)
        if m and m[3]==size: E.setdefault(m[2],[]).append((i,m[1],m[4][-34:]))
        if l.startswith(('draw','dispatch')):
            for a in re.findall(r'W([0-9a-f]+):'+size,l): W[a]=(i,N.get(st[-1],st[-1]) if st else '?')
            if h in st:
                seen+=1
                r=list(dict.fromkeys(re.findall(r's([0-9a-f]+):'+size,l)))
                miss=[a for a in r if a not in W]
                odd=[(a,W[a][0],[e for e in E.get(a,[]) if e[0]>W[a][0]]) for a in r if a in W and any(e[0]>W[a][0] for e in E.get(a,[]))]
                load=[(a,e) for a in r for e in E.get(a,[]) if 'memory' in e[2] or e[1]=='upload']
                print(' line',i,'reads',len(r),'not written here',miss[:8],'changed after the write',odd[:4],'loaded',load[:6])
            st=[]
    print('  written:',len(W),sorted({w[1] for w in W.values()}))
