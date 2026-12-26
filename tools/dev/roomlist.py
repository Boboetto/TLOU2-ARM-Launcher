"""roomlist.py <file.gpc>: a list for SHADPS4_COST_LIVE from a run with counters per draw: groups of pixel shaders by code size, passes, the dearest compute shaders"""
import re,collections,sys
b=[];h=None
for l in open(sys.argv[1]):
    r=l.rstrip('\n').split('\t')
    if r[0].startswith('=='): b.append({}); continue
    if r[0]=='keys': h=r[1:]; continue
    if len(r)==len(h)+1: b[-1][r[0]]=[float(x) for x in r[1:]]
b=b[1:]; ix={n:i for i,n in enumerate(h)}
G=collections.defaultdict(collections.Counter); cs=collections.Counter()
for q in b:
    for k,v in q.items():
        m=re.search(r' 960x540 c([12]) .*fs_0x(\w+),.*\[f (\d+)',k)
        if m:
            s=int(m[3]); g='ge24K' if s>=24576 else '16-24K' if s>16256 else '8-16K' if s>=8192 else 'lt8K'; G['c%s_%s'%(m[1],g)][m[2]]+=v[ix['Mcycles']]/len(b)*2
        m=re.search(r'cs_0x(\w+)',k)
        if m: cs[m[1]]+=v[ix['Mcycles']]/len(b)*2
for g,c in sorted(G.items()):
    if sum(c.values())>.1: print(' '.join('ps='+x for x in c)+f' [{g}: {sum(c.values()):.2f} Mc as draws]')
for m in ('skip','pixel'):
    for p in ('960x540:1','960x540:2','960x540:6','960x540:7','1024x1024:0','1800x1800:0'): print(f'pass={p}:{m}')
print('pass=960x540:0:skip\npass=1920x1038:1:skip')
for x,v in cs.most_common(24): print(f'rep={x} [{v:.2f} Mc alone]')
print('barriers=4\npasses=4')
