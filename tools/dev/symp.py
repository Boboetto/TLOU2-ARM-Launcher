"""symp.py <pid> <perf data> : resolves samples of a live process to functions (self), using its maps and llvm-symbolizer in the container"""
import sys,subprocess,collections,os,re
pid,data=sys.argv[1:3]; R='/home/armada/Progetti/TLOU2-ARM/'; maps=[]
for l in open(f'/proc/{pid}/maps'):
    a=l.split(None,5)
    if 'x' in a[1] and len(a)>5: lo,hi=[int(x,16) for x in a[0].split('-')]; maps.append((lo,hi,int(a[2],16),a[5].strip()))
env=dict(os.environ,LD_LIBRARY_PATH=R+'opt/perf/lib')
out=subprocess.run([R+'opt/perf/perf','script','-i',data,'-G','-F','ip'],env=env,capture_output=True,text=True).stdout
ips=[int(x,16) for x in re.findall(r'^\s*([0-9a-f]{6,16})\b',out,re.M)]
c=collections.Counter(ips); by=collections.defaultdict(list); res=collections.Counter()
first={}
for l in open(f'/proc/{pid}/maps'):
    a=l.split(None,5)
    if len(a)>5: f=a[5].strip(); first.setdefault(f,int(a[0].split('-')[0],16)-int(a[2],16))
for ip,n in c.items():
    if ip>>63 or ip>0xffff000000000000: res['[kernel]']+=n; continue
    m=next((m for m in maps if m[0]<=ip<m[1]),None)
    if not m: res['[jit/unknown]']+=n; continue
    by[m[3]].append((ip-first[m[3]],n))
for f,v in by.items():
    if not f.startswith('/var/home/armada') : res[os.path.basename(f)]+=sum(n for _,n in v); continue
    q='\n'.join(hex(a) for a,_ in v)+'\n'
    o=subprocess.run(['distrobox','enter','shadps4-dev','--','llvm-symbolizer','--obj='+f,'--functions=linkage','--demangle','--no-inlines'],input=q,capture_output=True,text=True).stdout
    names=[b.split('\n')[0] for b in o.split('\n\n') if b.strip()]
    for (a,n),name in zip(v,names): res[re.sub(r'\(.*','',name)[-90:]+' ['+os.path.basename(f)[:12]+']']+=n
t=sum(res.values()); print('samples',t)
for k,n in res.most_common(int(sys.argv[3]) if len(sys.argv)>3 else 45): print(f'{100*n/t:5.1f}% {k}')
