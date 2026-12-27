#!/usr/bin/python3
# affab.py <seconds per part> <rounds> <name=setting> ...: tries in turn, in a scene that stays the same, where the threads of the running game may run.
# setting: "workers:3-6,renderer:7,uclamp:512,recorder:0-6,..."; "-" = as the emulator set it. All is put back at the end.
import sys,os,re,time,subprocess,ctypes,struct,collections
S='work/s'
sec=float(sys.argv[1]); rounds=int(sys.argv[2]); conf=[a.split('=',1) for a in sys.argv[3:]]
pid=int(subprocess.run(['pgrep','-f','^[^ ]*/shadps4 -g '],capture_output=True,text=True).stdout.split()[0])
who={'workers':'NdJobWork','renderer':'shadPS4:Rendere','recorder':'shadPS4:VkRecor','decoder':'shadPS4:GpuComm','cpushader':'shadPS4:CpuShad','tables':'shadPS4:Tables','sche':'shadPS4:GpuSche','ajm':'shadPS4:AjmWork','pictures':'shadPS4:Picture'}
T=collections.defaultdict(list)
for t in os.listdir(f'/proc/{pid}/task'):
    n=open(f'/proc/{pid}/task/{t}/comm').read().strip()
    for k,c in who.items():
        if n.startswith(c): T[k].append(int(t))
first={t:os.sched_getaffinity(t) for v in T.values() for t in v}
libc=ctypes.CDLL(None,use_errno=True)
def uclamp(t,lo):
    b=ctypes.create_string_buffer(struct.pack('<IIQiIQQQII',56,0,0x18|0x20,0,0,0,0,0,lo,1024),56)
    r=libc.syscall(274,t,b,0)
    if r: print('uclamp',os.strerror(ctypes.get_errno()))
def slices(t,us): # a time slice of its own (0: the kernel's), as SHADPS4_WORKER_SLICE_MS does
    b=ctypes.create_string_buffer(struct.pack('<IIQiIQQQII',56,0,0,0,0,us*1000,0,0,0,0),56)
    if libc.syscall(274,t,b,0): print('slice',os.strerror(ctypes.get_errno()))
def cpus(s):
    r=set()
    for p in s.split('+'):
        a,_,b=p.partition('-'); r|=set(range(int(a),int(b or a)+1))
    return r
def put(s):
    for t,a in first.items():
        try: os.sched_setaffinity(t,a)
        except ProcessLookupError: pass
    want=0; cut=20000
    open('/sys/devices/system/cpu/cpufreq/policy0/scaling_max_freq','w').write(clock0)
    for i,g in gov.items():
        if open(GOV%i).read().strip()!=g: open(GOV%i,'w').write(g)
    for p in ([] if s=='-' else s.split(',')):
        k,_,v=p.partition(':')
        if k=='uclamp': want=int(v); continue
        if k=='slice': cut=int(v); continue
        if k[:3]=='gov': # gov0:performance: another governor for the cores of policy0
            open(GOV%int(k[3:]),'w').write(v); continue
        if k=='clock0': open('/sys/devices/system/cpu/cpufreq/policy0/scaling_max_freq','w').write(v); continue
        for t in T[k]: os.sched_setaffinity(t,cpus(v))
    global clamped
    if want or clamped:
        for t in T['workers']: uclamp(t,want)
    clamped=want
    global sliced
    if cut!=sliced:
        for t in T['workers']: slices(t,cut)
    sliced=cut
GOV='/sys/devices/system/cpu/cpufreq/policy%d/scaling_governor'; gov={i:open(GOV%i).read().strip() for i in (0,3,7)}
sliced=20000; clamped=0; clock0=open('/sys/devices/system/cpu/cpufreq/policy0/scaling_max_freq').read().strip()
log=os.path.join('Progetti/TLOU2-ARM',open(sys.argv[0].rsplit('/',1)[0]+'/'+os.environ['LOGNAME_OF']+'.log').read().strip())
f=open(log,errors='replace'); f.seek(0,2)
rd=lambda p:int(open(p).read())
R=collections.defaultdict(list)
try:
    for r in range(rounds):
        for name,s in (conf if r%2==0 else conf[::-1]):
            put(s); time.sleep(3); f.read(); t0=time.time(); clk=[]; tmp=[]
            while time.time()-t0<sec:
                time.sleep(0.5); clk.append([rd(f'/sys/devices/system/cpu/cpufreq/policy{i}/scaling_cur_freq')/1000 for i in (0,3,7)])
            t=re.sub(r'\x1b\[[0-9;]*m','',f.read())
            fps=[float(x) for x in re.findall(r'\[stats\][^\n]*?([\d.]+) fps',t)][1:]
            rend=[float(x) for x in re.findall(r'\[stats\][^\n]*?ms/frame: cpu ([\d.]+)',t)][1:]
            hot=max((rd(f'/sys/class/thermal/{z}/temp') for z in os.listdir('/sys/class/thermal') if z.startswith('thermal_zone') and 'cpu' in open(f'/sys/class/thermal/{z}/type').read()),default=0)/1000
            c=[sum(x[i] for x in clk)/len(clk) for i in range(3)]
            if fps: R[name].append((sum(fps)/len(fps),sum(rend)/max(1,len(rend)),*c,hot)); print(f'{name:14s} {R[name][-1][0]:.2f} fps  drawing {R[name][-1][1]:.1f} ms  clocks {c[0]:.0f} {c[1]:.0f} {c[2]:.0f}  {hot:.0f} C',flush=True)
finally:
    put('-')
print('--')
for n,v in R.items(): print(f'{n:14s} {sum(x[0] for x in v)/len(v):.2f} fps  drawing {sum(x[1] for x in v)/len(v):.1f} ms  clocks '+' '.join(f'{sum(x[i] for x in v)/len(v):.0f}' for i in (2,3,4)))
