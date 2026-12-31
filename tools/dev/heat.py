"""heat.py <seconds>: keeps the console near TARGET (74 C) while a test runs, by slowing down only what is hot.
Eco while the game loads and closes. In between Balanced, where the clock limit of the CPU cluster whose own sensors are hot
goes down in small steps and up again once it is cool. A cluster that gets close to the pause learns a lower limit, which rises
again only by a step every 20 s: a steady clock instead of sprints and pauses. The GPU gets Eco only when its own sensors are hot. The core sensors jump by 5 to 10 C within 20 ms, so all this goes
by means: over half a second for the limits; the game is paused (SIGSTOP) when the mean of a second reaches 78 C or one sample 84 C,
until the hottest sensor is below 71 C, as the last resort. The profile from before, set again at the end, writes back all limits."""
import sys,time,glob,re,signal,subprocess,os,collections
S=float(sys.argv[1]); TARGET=float(os.environ.get('TARGET','74')); LOAD=float(os.environ.get('LOAD','55'))
def rd(p):
    with open(p) as f: return f.read().strip()
def out(*a): print(time.strftime('%T'),*a,flush=True)
def profile(p): subprocess.run(['armada-power','profile',p],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
before=(subprocess.run(['armada-power','profile'],capture_output=True,text=True).stdout.split() or ['balanced'])[0].lower()
before=before if before in('eco','balanced','performance') else 'balanced'
def game():
    r=subprocess.run(['pgrep','-f','^[^ ]*/shadps4 -g '],capture_output=True,text=True).stdout.split(); return int(r[0]) if r else 0
zones=[]
for z in glob.glob('/sys/class/thermal/thermal_zone*'):
    try:
        t=rd(z+'/type'); f=open(z+'/temp'); f.read()
    except OSError: continue
    m=re.match(r'cpu(\d)',t); kind='gpu' if t.startswith('gpu') else None
    if m: n=int(m[1]); kind='policy0' if n<3 else 'policy3' if n<7 else 'policy7'
    zones.append((t,kind,f))
class Cluster:
    def __init__(s,name):
        s.p='/sys/devices/system/cpu/cpufreq/'+name; s.name=name; s.f=sorted(int(x) for x in rd(s.p+'/scaling_available_frequencies').split()); s.at=None; s.next=0; s.sum=0; s.n=0; s.learned=None; s.when=0; s.cap=s.capped=9**9
    def begin(s): s.top=int(rd(s.p+'/scaling_max_freq')); s.top=max([x for x in s.f if x<=s.top]); s.low=max([x for x in s.f if x<=s.top*0.6]+[s.f[0]]); s.at=s.top; s.learned=s.learned or s.top; s.put(min(s.at,s.learned)) if s.learned<s.top else None
    def put(s,x):
        if x!=s.at or s.cap!=s.capped:
            s.at=x; s.capped=s.cap; x=min(x,s.cap)
            with open(s.p+'/scaling_max_freq','w') as f: f.write(str(x))
    def learn(s,steps,now):
        i=s.f.index(min(s.at,s.learned)); s.learned=max(s.f[max(0,i-steps)],s.low); s.when=now; s.put(min(s.at,s.learned))
    def step(s,t,now):
        s.sum+=s.at; s.n+=1
        if t>=TARGET+2 and now-s.when>1: s.learn(1,now); s.next=now+0.2; return
        if s.learned<s.top and now-s.when>20 and t<TARGET-1: s.learned=s.f[s.f.index(s.learned)+1]; s.when=now
        if now<s.next: return
        i=s.f.index(s.at)
        if t>=TARGET: i-=1; s.next=now+0.5
        elif t<TARGET-2: i+=1; s.next=now+1
        else: return
        s.put(min(max(s.f[max(0,min(i,len(s.f)-1))],s.low),s.top,s.learned))
C={n:Cluster(n) for n in('policy0','policy3','policy7')}
H=collections.deque(); topm=0; top=0; where=''; pauses=0; paused=0; now_p='eco'; gpu_eco=False
def end(*_):
    if paused:
        try: os.kill(paused,signal.SIGCONT)
        except OSError: pass
    profile(before)
    print('hottest %d %s, highest mean of a second %.1f; pauses %d; mean limits %s MHz'%(top*1000,where,topm,pauses,' '.join('%s %.0f (last %.0f)'%(c.name,c.sum/c.n/1000,c.at/1000) for c in C.values() if c.n)),flush=True); os._exit(0)
signal.signal(signal.SIGTERM,end); signal.signal(signal.SIGINT,end); profile('eco'); t0=time.time()
try:
    user=lambda: os.path.exists(os.environ.get("XDG_RUNTIME_DIR","/tmp")+"/tlou2-user-plays") # as long as they like
    while (el:=time.time()-t0)<S or user():
        T={'gpu':0,'policy0':0,'policy3':0,'policy7':0,None:0}; h=(0,''); hk=None
        for t,k,f in zones:
            try: f.seek(0); v=int(f.read())/1000
            except (OSError,ValueError): continue
            if v>T[k]: T[k]=v
            if v>h[0]: h=(v,t); hk=k
        if h[0]>top: top=h[0]; where=h[1]+' at '+time.strftime('%T')
        now=time.time(); H.append((now,T,h[0]))
        while H and H[0][0]<now-1: H.popleft()
        half=[x for x in H if x[0]>=now-0.5]; M={k:sum(x[1][k] for x in half)/len(half) for k in T}
        mean=sum(x[2] for x in H)/len(H) if now-H[0][0]>0.7 else 0; topm=max(topm,mean)
        if not paused and (mean>=78 or h[0]>=84):
            paused=game()
            if paused: os.kill(paused,signal.SIGSTOP); pauses+=1; now_p=='balanced' and hk in C and C[hk].learn(2,time.time()); out('%.1f %s: paused, limits %s'%(h+(' '.join('%d'%((c.at or 0)//1000) for c in C.values()),)))
        elif paused and h[0]<71:
            try: os.kill(paused,signal.SIGCONT)
            except OSError: pass
            paused=0; H.clear(); continue
        gpu_eco=M['gpu']>=TARGET if not gpu_eco else M['gpu']>=TARGET-8
        want='eco' if el<LOAD or (el>S-20 and not user()) or gpu_eco else 'balanced'
        if want!=now_p:
            profile(want); now_p=want; out('%.1f %s: %s'%(h[0],h[1],want))
            if want=='balanced': time.sleep(0.1); [c.begin() for c in C.values()]
        if now_p=='balanced':
            # Lower limits for a comparison: lines "policy3 1171200" in work/s/heat.cap
            try: caps=dict((a.split()[0],int(a.split()[1])) for a in open('work/s/heat.cap'))
            except (OSError,IndexError,ValueError): caps={}
            for n,c in C.items():
                c.cap=caps.get(n,9**9)
                if c.cap!=c.capped: c.put(c.at)
            hot=M['policy7']>=TARGET+1 and C['policy7'].at==C['policy7'].low # not its own doing: its neighbours
            for n,c in C.items(): c.step(max(M[n],TARGET) if hot and n=='policy3' else M[n],now)
        time.sleep(0.05)
finally: end()
