import subprocess,re,collections,sys,os
S='work/s'; C=os.path.expanduser('~/.local/share/shadPS4/cache/CUSA10249-arm64/')
from concurrent.futures import ThreadPoolExecutor
def go(f):
    t=subprocess.run([S+'/shstat/shstat','-a',C+f],capture_output=True,text=True,timeout=60).stdout.split('\n')
    p=[];on=False
    for l in t:
        if l.startswith('shps'): on=True; continue
        if on and 'shpe' in l: break
        if on: p.append(l.strip())
    ops=collections.Counter()
    for l in p:
        l2=re.sub(r'\([a-z0-9]+\)','',l).strip()
        m=re.match(r'(\S+) (.*)',l2)
        if not m: continue
        op,a=m.groups(); d=a.split(',')[0]
        r=re.match(r'h?r(\d+)\.',d)
        if r and int(r.group(1))<48: ops[op.split('.')[0]]+=1
        if 'a0' in a or 'c<a0' in a or 'r<a0' in a: ops['relative']+=1
        if d.startswith('p0'): ops['pred']+=1
    return f,ops
L=open(S+'/ne/list').read().split()
c=collections.Counter(); combos=collections.Counter()
with ThreadPoolExecutor(3) as e:
    for f,o in e.map(go,L):
        for k in o: c[k]+=1
        combos[tuple(sorted(o))]+=1
print(c.most_common(20)); 
for k,v in combos.most_common(12): print(v,k)
