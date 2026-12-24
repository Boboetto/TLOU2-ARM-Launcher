"""ipmix.py <ips file> <library> <map base> <file offset of the map>: what kind of instruction the samples stand at (perf script, by function of the game library)
ips lines: count event ip function"""
import sys,re,subprocess,collections
ips,lib,base,off=sys.argv[1],sys.argv[2],int(sys.argv[3],16),int(sys.argv[4],16)
R=[]
f=open(lib,'rb')
for l in open(ips):
    a=l.split(None,3); c=int(a[0]); ip=int(a[2],16); fn=a[3].split('+')[0].strip() if len(a)>3 else '?'
    f.seek(ip-base+off-16); b=f.read(24); R.append((c,ip,fn,b))
W=sorted({w for r in R for w in (r[3][12:16],r[3][16:20])})
txt='\n'.join(' '.join('0x%02x'%x for x in w) for w in W)+'\n'
o=subprocess.run(['distrobox','enter','shadps4-dev','--','llvm-mc','--disassemble','--triple=aarch64','--mattr=+all'],input=txt,capture_output=True,text=True).stdout
L=[x.strip() for x in o.split('\n') if x.strip() and not x.strip().startswith('.')]
assert len(L)==len(W),(len(L),len(W)); D=dict(zip(W,L))
def kind(t):
    m=t.split()[0]
    if m in('ldapr','ldar','ldaprb','ldaprh','ldarb','ldarh','ldapur','ldapurb','ldapurh'): return 'load acquire'
    if m.startswith('stlr') or m.startswith('stlur'): return 'store release'
    if m.startswith('dmb'): return 'barrier'
    if re.match(r'(cas|swp|ldadd|ldset|ldclr|ldeor|ldxr|ldaxr|stxr|stlxr)',m): return 'atomic'
    if m.startswith('ld') or m.startswith('st'):
        r=re.search(r'\[(\w+)',t); return ('load ' if m.startswith('ld') else 'store ')+('sp' if r and r[1]=='sp' else 'other')
    if m in('bl','blr','ret','br'): return 'call/return'
    if m.startswith('b.') or m in('b','cbz','cbnz','tbz','tbnz'): return 'branch'
    if m.startswith('f') or re.search(r'\bv\d+\.',t) or re.search(r'\b[qds]\d+\b',t): return 'vector'
    return 'integer'
K=collections.Counter(); P=collections.Counter(); n=0; F=collections.defaultdict(collections.Counter)
for c,ip,fn,b in R:
    if 'F_1a00350' in fn or 'rx_idle' in fn: K['(spin)']+=c; n+=c; continue
    k=kind(D[b[16:20]]); K[k]+=c; P[kind(D[b[12:16]])]+=c; F[fn][k]+=c; n+=c
print('samples',n)
for k,c in K.most_common(): print('%5.1f %% at %-14s   %5.1f %% just after one'%(100*c/n,k,100*P[k]/n))
B=collections.Counter()
for c,ip,fn,b in R:
    t=D[b[16:20]]; m=re.search(r'\[(\w+)',t)
    if m and not('F_1a00350' in fn): B[m[1]]+=c
print('base registers',B.most_common(8))
