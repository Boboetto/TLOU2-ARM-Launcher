"""cost.py <log> <n>: the lines of the last round of SHADPS4_COST_LIVE, dearest first"""
import re,sys  # "rep" lines: eight more rounds, so an eighth of the loss is the cost
last={}
for l in open(sys.argv[1],errors='replace'):
    m=re.search(r'\[live\] (-?[\d.]+) Mcycles (-?[\d.]+) ms saved of ([\d.]+) \(x(\d+)\): (.*?)\s*(\x1b.*)?$',l)
    if m: k=-8 if m[5].startswith("rep=") or ":rep" in m[5] else -4 if re.match("(barriers|passes|copies)=4",m[5]) else 1; last[m[5]]=(float(m[1])/k,float(m[2])/k,int(m[4]))
for k,v in sorted(last.items(),key=lambda x:-x[1][0])[:int(sys.argv[2])]: print(f'{v[0]:6.2f} Mc {v[1]:6.2f} ms x{v[2]} {k}')
print('sum %.1f Mc over %d'%(sum(v[0] for v in last.values()),len(last)))
