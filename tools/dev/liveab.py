#!/usr/bin/python3
# liveab.py <test name> <s per part> <rounds> <name=setting,setting> ...: compares settings of the emulator (Common::LiveValue) in the running, still scene.
# setting: cloth:2,table_rests:1 ; "-" = the usual values. The test is started with SHADPS4_LIVE=work/s/live.txt (town.sh and scene.sh pass it on).
import sys,os,re,time,collections,statistics
R=''; name,sec,rounds=sys.argv[1],float(sys.argv[2]),int(sys.argv[3]); conf=[a.split('=',1) for a in sys.argv[4:]]
p=os.popen("pgrep -f '^[^ ]*/shadps4 -g '").read().split()[0]
log=open(R+open(R+'work/s/'+name+'.log').read().strip(),errors='replace'); log.seek(0,2)
def put(s):
    open(R+'work/s/live.n','w').write(''.join(x.replace(':','=')+'\n' for x in s.split(',')) if s!='-' else ''); os.replace(R+'work/s/live.n',R+'work/s/live.txt')
def snap():
    r=collections.Counter()
    for t in os.listdir(f'/proc/{p}/task'):
        try:
            a,b,_=[int(x) for x in open(f'/proc/{p}/task/{t}/schedstat').read().split()]; c=open(f'/proc/{p}/task/{t}/comm').read().strip()
        except OSError: continue
        k='w' if c.startswith('NdJobW') else 'e'
        r[k]+=a; r[k+'l']+=b
    return r
film=R+'work/light/'+name+'.rgb'; frames=lambda: os.path.getsize(film)/43200
T=collections.defaultdict(list)
try:
    for r in range(rounds):
        for n,s in (conf if r%2==0 else conf[::-1]):
            put(s); time.sleep(2.5); log.read(); a=snap(); t0=time.time(); f0=frames(); clk=[]
            while time.time()-t0<sec: time.sleep(0.5); clk.append([int(open(f'/sys/devices/system/cpu/cpufreq/policy{i}/scaling_cur_freq').read())/1000 for i in(3,7)])
            f1=frames(); d=time.time()-t0; b=snap(); x=re.sub(r'\x1b\[[0-9;]*m','',log.read())
            st=[l for l in x.split('\n') if '[stats]' in l]; g=[float(v) for l in st for v in re.findall(r'gpu [\d.]+ Mcycles, ([\d.]+) ms',l)]; m=[float(v) for l in st for v in re.findall(r'ms/frame: cpu ([\d.]+)',l)]
            fps=(f1-f0)/d; mean=lambda v:sum(v)/max(1,len(v))
            v=[fps,mean(m),mean(g)]+[(b[k]-a[k])/1e6/max(1,f1-f0) for k in('w','wl','e','el')]+[mean([c[i] for c in clk]) for i in(0,1)]+[mean([float(v) for l in st for v in re.findall(p,l)]) for p in(r'gpu ([\d.]+) Mcycles',r'barriers (\d+)',r'textures ([\d.]+)',r'passes (\d+)')]
            T[n].append(v); print('%-10s %5.2f fps  renderer %4.1f  gpu %4.1f ms  | per frame ms: workers %5.1f + in line %5.1f, emulator %5.1f + %5.1f | clocks %4.0f %4.0f | %5.2f Mcycles, %4.0f barriers, %4.1f textures, %3.0f passes'%(n,*v),flush=True)
finally: put('-')
print('--')
for n,_ in conf:
    v=[sum(c)/len(c) for c in zip(*T[n])]; print('%-10s %5.2f fps  renderer %4.1f  gpu %4.1f ms  | per frame ms: workers %5.1f + in line %5.1f, emulator %5.1f + %5.1f | clocks %4.0f %4.0f | %5.2f Mcycles, %4.0f barriers, %4.1f textures, %3.0f passes'%(n,*v))
