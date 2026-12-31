"""rxmix.py <perf.data> <librx_game.so> [functions]: what the recompiled code spends its time on: the kinds of instructions around each sample (12 before to 4 after),
above all loads and stores of the guest's registers (through the pointer to GuestContext)"""
import sys,subprocess,struct,re,os,collections as C
R=''; data,lib=sys.argv[1:3]; top=int(sys.argv[3]) if len(sys.argv)>3 else 12
env=dict(os.environ,LD_LIBRARY_PATH=R+'opt/perf/lib'); P=R+'opt/perf/perf'
mm=subprocess.run(f"{P} script -i {data} --show-mmap-events -F comm,ip 2>/dev/null | grep -a 'MMAP.*librx_game' | head -40",shell=True,capture_output=True,text=True,env=env).stdout
maps=[(int(a,16),int(b,16),int(c,16)) for a,b,c in re.findall(r'\[(0x[0-9a-f]+)\((0x[0-9a-f]+)\) @ (0x[0-9a-f]+|0)',mm)]
f=open(lib,'rb').read()
out=subprocess.run(f"{P} script -i {data} -F period,ip,sym,symoff,dso 2>/dev/null",shell=True,capture_output=True,text=True,errors='replace',env=env).stdout
S=C.Counter(); samples=0; period=1; first=False
for l in out.split('\n'):
    m=re.match(r'\s*(\d+)\s*$',l)
    if m: period=int(m[1]); first=True; continue
    m=re.match(r'\s*([0-9a-f]+) (\S.*?)\+0x([0-9a-f]+) \(.*librx_game',l) if first else None
    first=False
    if m: S[(int(m[1],16),m[2],int(m[3],16))]+=period; samples+=1
def off(ip):
    a,l,o=maps[0]; x=ip-a+o # one piece of the file, whatever the kernel made of its mapping
    return x if 0<=x<len(f)-64 else None
def word(o): return struct.unpack_from('<I',f,o)[0]
ctx={}
def base(fn,start):
    if fn not in ctx:
        r={0}
        for k in range(80):
            w=word(start+4*k)
            if w&0xffffffe0==0xaa0003e0: r.add(w&31); break
        ctx[fn]=r
    return ctx[fn]
def kind(w,cb):
    if w&0x0a000000==0x08000000: # loads and stores
        rn=w>>5&31; top5=w>>27&7
        if w&0x3b000000==0x18000000: return 'constant load'
        pair=w&0x38000000==0x28000000; load=bool(w>>22&1) if pair or w&0x04000000==0 or True else 0
        if not pair: load=bool(w>>22&3) if not w&0x04000000 else bool(w>>22&1)
        who='guest registers' if rn in cb and rn!=31 else 'stack' if rn==31 else 'memory'
        if w&0x3f000000==0x08000000: return 'atomic'
        return who+(' load' if load else ' store')
    if w&0xfc000000==0x94000000 or w&0xfffffc1f==0xd63f0000: return 'call'
    if w&0x1c000000==0x14000000: return 'branch'
    if w&0x0e000000==0x0e000000: return 'vector and float'
    if w&0x1e000000==0x0a000000 or w&0x1c000000==0x10000000 or w&0x0e000000==0x0a000000: 
        if (w&0x1f==31 and w>>29&3==3) : return 'compare'
        return 'integer'
    return 'other'
T=C.Counter(); F=C.defaultdict(C.Counter); N=C.Counter(); lost=0
for (ip,fn,so),c in S.items():
    o=off(ip)
    if o is None: lost+=c; continue
    cb=base(fn,o-so); N[fn]+=c
    lo=max(o-so,o-48)
    ws=[kind(word(x),cb) for x in range(lo,o+20,4)]
    for k in ws: T[k]+=c/len(ws); F[fn][k]+=c/len(ws)
s=sum(T.values()); print(samples,'samples, weighted by their time;',lost,'not placed'); 
for k,v in T.most_common(): print('%5.1f %%  %s'%(100*v/s,k))
for fn,c in N.most_common(top):
    t=F[fn]; q=sum(t.values()); print('%4.1f %% %-34s'%(100*c/s,fn[:34]),', '.join('%s %.0f'%(k,100*v/q) for k,v in t.most_common(6)))
