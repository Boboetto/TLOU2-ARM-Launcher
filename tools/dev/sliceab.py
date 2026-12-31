"""sliceab.py <name> <s per part> <rounds> "<label>=<thread>:<ms>[,<thread>@<cores>...]" ...: time slices of the emulator's threads, set from outside and compared in turn in one running scene (ms 0 = the kernel's own); prints fps, renderer, GPU and how long each thread stands in line for a core"""
import sys,os,re,time,ctypes,struct,collections,subprocess
R=''; name=sys.argv[1]; sec=float(sys.argv[2]); rounds=int(sys.argv[3])
cores=lambda x:{c for y in x.split('+') for c in range(int(y.split('-')[0]),int(y.split('-')[-1])+1)}
one=lambda x:(x.split('@')[0],cores(x.split('@')[1])) if '@' in x else (x.rsplit(':',1)[0],float(x.rsplit(':',1)[1]))
conf=[(a.split('=')[0],[one(x) for x in a.split('=')[1].split(',') if x]) for a in sys.argv[4:]]
p=int(subprocess.check_output(['pgrep','-f','^[^ ]*/shadps4 -g ']).split()[0]); libc=ctypes.CDLL(None,use_errno=True)
log=open(R+open(R+'work/s/'+name+'.log').read().strip(),errors='replace'); log.seek(0,2)
def threads():
    r={}
    for t in os.listdir(f'/proc/{p}/task'):
        try: r[int(t)]=open(f'/proc/{p}/task/{t}/comm').read().strip()
        except OSError: pass
    return r
def setslice(t,ms):
    b=ctypes.create_string_buffer(56)
    if libc.syscall(275,t,b,56,0): return
    v=list(struct.unpack('<IIQiIQQQII',b.raw)); v[0]=56; v[2]=0; v[5]=int(ms*1e6)
    if libc.syscall(274,t,ctypes.create_string_buffer(struct.pack('<IIQiIQQQII',*v),56),0): print('refused',t,ctypes.get_errno())
keys=sorted({k for _,c in conf for k,v in c if not isinstance(v,set)}); usual={}
def put(c):
    d={k:v for k,v in c if not isinstance(v,set)}; m=[(k,v) for k,v in c if isinstance(v,set)]
    for t,n in threads().items():
        try:
            if t not in usual: usual[t]=os.sched_getaffinity(t)
            want=usual[t]
            for k,v in m:
                if n.startswith(k) or (k=='others' and not n.startswith('shadPS4:Rendere')): want=(usual[t]&v) or usual[t]
            if os.sched_getaffinity(t)!=want: os.sched_setaffinity(t,want)
        except OSError: pass
        for k in keys:
            if n.startswith(k): setslice(t,d.get(k,0))
def where(names,at):
    for t,n in names.items():
        k='workers' if n.startswith('NdJobW') else n.replace('shadPS4:','')[:8]
        if any(k.startswith(x) for x in show):
            try: f=open(f'/proc/{p}/task/{t}/stat').read().rsplit(')',1)[1].split()
            except OSError: continue
            if f[0]=='R': at[k]['0-2' if int(f[36])<3 else '3-6' if int(f[36])<7 else '7']+=1
def snap():
    r=collections.defaultdict(lambda:[0,0])
    for t,n in threads().items():
        try: a,b,_=[int(x) for x in open(f'/proc/{p}/task/{t}/schedstat').read().split()]
        except OSError: continue
        k='workers' if n.startswith('NdJobW') else n.replace('shadPS4:','')[:8]
        r[k][0]+=a; r[k][1]+=b
    return r
film=R+'work/light/'+name+'.rgb'; T=collections.defaultdict(list); W=collections.defaultdict(list); mean=lambda v:sum(v)/max(1,len(v))
show=['workers','Rendere','GpuComm','VkRecor','CpuShad','Tables','GpuSche','GpuDone']
def out(n,v): print('%-9s %5.2f fps  renderer %4.1f idle %4.1f | cpu clock %4.0f | ms in line per frame: '%(n,*v[:4])+' '.join('%s %.1f'%(k,x) for k,x in zip(show,v[4:])),flush=True)
try:
    for r in range(rounds):
        for n,c in (conf if r%2==0 else conf[::-1]):
            put(c); time.sleep(2); log.read(); a=snap(); t0=time.time(); f0=os.path.getsize(film)/43200; clk=[]; at=collections.defaultdict(collections.Counter); names=threads()
            while time.time()-t0<sec: time.sleep(0.25); where(names,at); clk.append(int(open('/sys/devices/system/cpu/cpufreq/policy3/scaling_cur_freq').read())/1000)
            f=os.path.getsize(film)/43200-f0; d=time.time()-t0; b=snap(); st=re.sub(r'\x1b\[[0-9;]*m','',log.read()); g=re.findall(r'ms/frame: cpu ([\d.]+) idle ([\d.]+)',st)
            v=[f/d,mean([float(x[0]) for x in g]),mean([float(x[1]) for x in g]),mean(clk)]+[sum(b[k][1]-a[k][1] for k in b if k.startswith(s))/1e6/max(1,f) for s in show]
            T[n].append(v); out(n,v); W[n].append(at)
finally: put([])
print('--')
for n,_ in conf: out(n,[mean(c) for c in zip(*T[n])])
for n,_ in conf:
    c=collections.defaultdict(collections.Counter)
    for a in W[n]:
        for k in a: c[k]+=a[k]
    print('%-9s running on: '%n+'; '.join('%s '%k+' '.join('%s: %.0f%%'%(x,100*y/sum(c[k].values())) for x,y in sorted(c[k].items())) for k in sorted(c)))
