# rq.py <s>: per thread of the game: share of the time it ran, stood in line for a core, slept
import os,sys,time
p=os.popen("pgrep -f '^[^ ]*/shadps4 -g '").read().split()[0]
def snap():
    r={}
    for t in os.listdir(f'/proc/{p}/task'):
        try: r[t]=[int(x) for x in open(f'/proc/{p}/task/{t}/schedstat').read().split()]+[open(f'/proc/{p}/task/{t}/comm').read().strip()]
        except OSError: pass
    return r
a=snap(); t0=time.time(); time.sleep(float(sys.argv[1])); b=snap(); d=(time.time()-t0)*1e9
R=[(100*(b[t][0]-a[t][0])/d,100*(b[t][1]-a[t][1])/d,(b[t][2]-a[t][2])/d*1e9,b[t][3]) for t in b if t in a]
print(' runs %  in line %  turns/s'); R.sort(reverse=True)
for r in R[:22]: print('%6.1f %8.1f %9.0f  %s'%r)
print('%6.1f %8.1f            all'%(sum(r[0] for r in R),sum(r[1] for r in R)))
