"""cost.py <log> <n>: the lines of the last round of SHADPS4_COST_LIVE, dearest first"""
import re,sys
last={}
for l in open(sys.argv[1],errors='replace'):
    m=re.search(r'\[live\] (-?[\d.]+) Mcycles (-?[\d.]+) ms saved of ([\d.]+) \(x(\d+)\): (.*?)\s*(\x1b.*)?$',l)
    if m: last[m[5]]=(float(m[1]),float(m[2]),int(m[4]))
for k,v in sorted(last.items(),key=lambda x:-x[1][0])[:int(sys.argv[2])]: print(f'{v[0]:6.2f} Mc {v[1]:6.2f} ms x{v[2]} {k}')
print('sum %.1f Mc over %d'%(sum(v[0] for v in last.values()),len(last)))
