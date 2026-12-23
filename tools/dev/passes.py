"""passes.py <trace>: time of every render pass against its number of draws, grouped by kind"""
import sys,re,collections
g=collections.defaultdict(list); rp=None
for l in open(sys.argv[1],errors='replace'):
    m=re.match(r'(\d{16})\s+([+-]\d+): (\w+) ?(.*)',l)
    if not m: continue
    t=int(m[1]); n=m[3]
    if n=='start_render_pass': rp=dict(re.findall(r'(\w+)=([^,]*)',m[4])); t0=t
    elif n=='end_render_pass' and rp:
        d=dict(re.findall(r'(\w+)=([^,]*)',m[4])); g[(rp['width']+'x'+rp['height'],rp['attachment_count'],rp['storeCPP'])].append((int(d.get('drawCount',d.get('draws',0)) or 0),(t-t0)/1e3)); rp=None
if len(sys.argv)>2: print(d)
for k,v in sorted(g.items(),key=lambda x:-sum(y[1] for y in x[1]))[:7]:
    b=collections.defaultdict(list)
    for a,c in v: b[a.bit_length()].append((a,c))
    print(k,len(v),' '.join(f'[{sum(x[0] for x in q)/len(q):.0f} draws: {sum(x[1] for x in q)/len(q):.0f}us x{len(q)}]' for _,q in sorted(b.items())))
