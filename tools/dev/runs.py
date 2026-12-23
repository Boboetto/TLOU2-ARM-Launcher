"""runs.py <trace> <frames>: how dispatches follow each other: same shader or another, in the same command buffer"""
import sys,re,collections
prev=None; kinds=collections.Counter(); ms=collections.Counter(); t0=None; pair=collections.Counter(); pms=collections.Counter()
F=float(sys.argv[2])
for l in open(sys.argv[1],errors='replace'):
    m=re.match(r'(\d{16})\s+([+-]\d+): (\w+) ?(.*)',l)
    if not m: continue
    t=int(m[1]); n=m[3]
    if n=='start_compute' or n=='start_compute_indirect':
        s=re.search(r'cs_sha1=(\w{10})',m[4]); s=s[1] if s else 'indirect'
        k='same' if prev==s else 'first' if prev is None else 'change'
        cur=(s,k); t0=t; p=prev
    elif n in('end_compute','end_compute_indirect') and t0:
        kinds[cur[1]]+=1; ms[cur[1]]+=t-t0
        if cur[1]=='change': pair[(p,cur[0])]+=1; pms[(p,cur[0])]+=t-t0
        prev=cur[0]; t0=None
    elif n.startswith('end_'): pass
    elif n.startswith('start_') and n not in('start_compute','start_compute_indirect'): prev=None
for k in kinds: print(f'{k:8} {kinds[k]/F:7.1f} per frame {ms[k]/F/1e6:6.2f} ms')
for k,v in pms.most_common(24): print(f'{v/F/1e6:6.2f} ms x{pair[k]/F:6.1f}  {k[0]} -> {k[1]}')
