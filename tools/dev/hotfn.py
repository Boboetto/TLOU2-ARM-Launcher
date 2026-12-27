# hotfn.py <perf.data> <out.fn>: share of the cycles of each function of the game (leaf only); needs the librx_game.so that ran
import subprocess,sys,re,collections,os
env=dict(os.environ,LD_LIBRARY_PATH='opt/perf/lib')
p=subprocess.Popen(['opt/perf/perf','script','-i',sys.argv[1],'-F','comm,period,ip,sym,dso'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,errors='replace',env=env)
c=collections.Counter(); per=0; want=False; allp=0
for l in p.stdout:
    if l[:1] not in ' \t\n':
        m=re.search(r'\s(\d+)\s*$',l); per=int(m.group(1)) if m else 0; want=True; allp+=per
    elif want and l.strip():
        want=False; m=re.search(r'rx_guest::(F_[0-9a-f]+)\(',l)
        if m: c[m.group(1)]+=per
T=sum(c.values()) or 1
print(sys.argv[1],len(c),'functions,',round(T/allp*100,1),'% of all cycles')
open(sys.argv[2],'w').writelines(f'{k} {v/T:.9f}\n' for k,v in c.most_common())
