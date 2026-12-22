"""tl.py <log> [from ms] [to ms] [words to leave out, comma]: the events of the last recorded window (SHADPS4_TIMELINE=1), equal ones in a row joined"""
import re,sys
rows=[];names={}
for l in open(sys.argv[1],errors='replace'):
    m=re.search(r'\[tln\] (\d+) (.+)$',l.strip())
    if m: names[m.group(1)]=m.group(2); continue
    m=re.search(r'\[tl\] ([0-9.]+) (\d+) (.+) (0x[0-9a-f]+|0)$',l.strip())
    if m:
        t=float(m.group(1))
        if rows and t<rows[-1][0]-50: rows=[]
        rows.append((t,m.group(2),m.group(3),int(m.group(4),16)))
a=float(sys.argv[2]) if len(sys.argv)>2 else 0; b=float(sys.argv[3]) if len(sys.argv)>3 else 200
skip=['vblank']+(sys.argv[4].split(',') if len(sys.argv)>4 else [])
last={};out=[]
for t,th,w,v in rows:
    n=names.get(th,th)
    if not a<=t<=b or any(s in w or s in n for s in skip): continue
    if th in last and last[th][0]==w and last[th][1]>=len(out)-(25 if w in('slept','gpu done','cond woke') else 1):
        i=last[th][1]; out[i][3]+=1; out[i][4]=t; continue
    last[th]=(w,len(out)); out.append([t,n,w,1,t,v])
for t,n,w,c,e,v in out: print(f"{t:7.1f} {n[-22:]:22} {w} {v:#x}"+(f"  x{c} until {e:.1f}" if c>1 else ''))
