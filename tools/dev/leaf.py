"""leaf.py <maps> <perf data>: share of samples by the library they are in"""
import sys,subprocess,collections,os,re
R='/home/armada/Progetti/TLOU2-ARM/'; maps=[]
for l in open(sys.argv[1]):
    a=l.split(None,5)
    if len(a)<6 or 'x' not in a[1]: continue
    lo,hi=[int(x,16) for x in a[0].split('-')]; maps.append((lo,hi,os.path.basename(a[5].strip())))
env=dict(os.environ,LD_LIBRARY_PATH=R+'opt/perf/lib')
out=subprocess.run([R+'opt/perf/perf','script','-i',sys.argv[2],'-F','ip'],env=env,capture_output=True,text=True).stdout
c=collections.Counter(); t=0
def mod(ip): return '[kernel]' if ip>>63 else next((m[2] for m in maps if m[0]<=ip<m[1]),'?')
under=collections.Counter()
for ch in out.split('\n\n'):
    ips=[int(m[1],16) for l in ch.split('\n') if (m:=re.match(r'\s*([0-9a-f]+)',l))]
    if not ips: continue
    t+=1; ms=[mod(i) for i in ips]; c[ms[0]]+=1
    lead=next((m for m in ms if 'freedreno' in m),None)
    if lead: under['driver incl. libc/kernel below it']+=1
print(t); [print(f'{100*n/t:5.1f}% {k}') for k,n in c.most_common(10)]; print({k:round(100*n/t,1) for k,n in under.items()})
