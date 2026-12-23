# capab.py <run log> <seconds> [high kHz] [phase s]: while the game runs, switches the clock limit of the fast core (cpu7)
# between the profile's own value and a higher one, and compares both. Only in Balanced and below 74 C; always puts the old value back.
import sys,time,re,glob,signal,statistics as st
log,T=sys.argv[1],float(sys.argv[2]); high=int(sys.argv[3]) if len(sys.argv)>3 else 2476800; ph=float(sys.argv[4]) if len(sys.argv)>4 else 8
F='/sys/devices/system/cpu/cpufreq/policy7/scaling_max_freq'; LOW=2092800
rd=lambda p:int(open(p).read())
zones=[]
for z in glob.glob('/sys/class/thermal/thermal_zone*/temp'):
    try: rd(z); zones.append(z)
    except (OSError,ValueError): pass
def hot():
    m=0
    for z in zones:
        try: m=max(m,rd(z))
        except (OSError,ValueError): pass
    return m/1000
def put(v): open(F,'w').write(str(v))
def back(*a):
    if rd(F)>LOW: put(LOW)
    if a: sys.exit(1)
signal.signal(signal.SIGTERM,back); signal.signal(signal.SIGINT,back)
f=open(log,'rb'); f.seek(0,2); R={'low':[],'high':[]}; H={'low':0,'high':0}; end=time.time()+T; k=0
pat=re.compile(rb'([\d.]+) fps, (\d+) ms/frame: cpu (\d+) idle (\d+) \| draws (\d+).*?gpu ([\d.]+) Mcycles, ([\d.]+) ms')
try:
    while time.time()<end:
        now=rd(F); want='high' if k%2 else 'low'; k+=1
        if now<LOW: time.sleep(1); f.read(); continue          # Eco: the guard has cooled down, leave it alone
        if want=='high' and hot()>=74: want='low'
        put(high if want=='high' else LOW); t0=time.time(); time.sleep(2); f.read()
        while time.time()<t0+ph:
            time.sleep(.25); h=hot(); H[want]=max(H[want],h)
            if want=='high' and h>=77: put(LOW); break
        for m in pat.finditer(f.read()): R[want].append([float(x) for x in m.groups()])
finally: back()
for n,r in R.items():
    if r: print(n,'n=%d fps %.2f cpu %.1f ms idle %.1f draws %.0f gpu %.1f Mcyc hottest %.1f'%(len(r),*[st.mean(x[i] for x in r) for i in (0,2,3,4,5)],H[n]))
