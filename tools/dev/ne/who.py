import subprocess,re,collections,os,struct
from concurrent.futures import ThreadPoolExecutor
S='work/s'; C=os.path.expanduser('~/.local/share/shadPS4/cache/CUSA10249-arm64/')
def names(f):
    w=struct.unpack('<%dI'%(os.path.getsize(C+f)//4),open(C+f,'rb').read()); i=5; nm={}; b={}
    while i<len(w):
        n=w[i]>>16; o=w[i]&0xffff
        if o==5: nm[w[i+1]]=b''.join(struct.pack('<I',x) for x in w[i+2:i+n]).split(b'\0')[0].decode()
        if o==71 and w[i+2]==33: b[w[i+1]]=w[i+3]
        i+=n
    r=collections.defaultdict(set)
    for k,v in b.items(): r[v].add(nm.get(k,'?'))
    return r
def go(f):
    t=subprocess.run([S+'/shstat/shstat','-a',C+f],capture_output=True,text=True,timeout=60).stdout.split('\n')
    on=False; res=set(); n=names(f)
    for l in t:
        if l.startswith('shps'): on=True; continue
        if on and 'shpe' in l: break
        m=on and re.search(r'isam.*t#(\d+)',l)
        if m: res.add('/'.join(sorted(n[int(m.group(1))//2])))
    return f,res
c=collections.Counter()
with ThreadPoolExecutor(3) as e:
    for f,r in e.map(go,open(S+'/ne/list').read().split()):
        c[tuple(sorted(re.sub(r'ssbo_\d+(_\d+)?','ssbo',x) for x in r))]+=1
for k,v in c.most_common(): print(v,k)
