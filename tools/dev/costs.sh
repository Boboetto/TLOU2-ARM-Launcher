#!/bin/bash
# costs.sh <seconds> (WHAT="passes" or "shaders" or lines of its own): in a running test that was started by at.sh: what each compute shader and each kind of pass costs in GPU cycles (SHADPS4_COST_LIVE); names from shnames.txt
printf '%b\n' "${WHAT:-passes\nshaders}" > $S/cost.txt; a=$(stat -c %s $L); sleep ${1:-240}; : > $S/cost.txt
tail -c +$a $L | sed 's/\x1b\[[0-9;]*m//g' | grep -a "\[live\]" > $S/$n.costs
python3 -I - $S/$n.costs $S/shnames.txt <<'P'
import re,sys
N={}
for l in open(sys.argv[2],errors='replace'):
    w=l.split()
    if len(w)>1: N[w[0].lower().removeprefix('0x')]=w[1]
last={}
for l in open(sys.argv[1],errors='replace'):
    m=re.search(r'\[live\] (-?[\d.]+) Mcycles (-?[\d.]+) ms saved of ([\d.]+) \(x(\d+)\): (.*)',l)
    if m: last[m[5]]=(float(m[1]),float(m[3]),int(m[4]))
print(len(last),'variants')
for k,v in sorted(last.items(),key=lambda x:-abs(x[1][0]))[:60]:
    h=re.search(r'cs=([0-9a-f]+)',k); print('%7.2f of %5.1f x%d %s %s'%(v[0],v[1],v[2],k,N.get(h[1],'') if h else ''))
P
