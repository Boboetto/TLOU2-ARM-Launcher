# ab2.py <test name> <s per part> <rounds> <name=command>...: with and without a helper program in the running scene; {p} is the game, {s} the seconds
import sys,os,re,time,subprocess,collections
R=''; name,sec,rounds=sys.argv[1],float(sys.argv[2]),int(sys.argv[3]); conf=[a.split('=',1) for a in sys.argv[4:]]
p=os.popen("pgrep -f '^[^ ]*/shadps4 -g '").read().split()[0]
log=open(R+open(R+'work/s/'+name+'.log').read().strip(),errors='replace'); log.seek(0,2)
def snap():
    r=collections.Counter()
    for t in os.listdir(f'/proc/{p}/task'):
        try:
            a,b,_=[int(x) for x in open(f'/proc/{p}/task/{t}/schedstat').read().split()]; c=open(f'/proc/{p}/task/{t}/comm').read().strip()
        except OSError: continue
        k='workers' if c.startswith('NdJobW') else 'renderer' if 'Rendere' in c else 'tables' if 'Tables' in c else 'rest'
        r[k]+=a; r[k+' line']+=b
    return r
def temp():
    return max(int(open(f'/sys/class/thermal/{z}/temp').read()) for z in os.listdir('/sys/class/thermal') if z.startswith('thermal_zone') and 'cpu' in open(f'/sys/class/thermal/{z}/type').read())/1000
T=collections.defaultdict(list)
for r in range(rounds):
    for on,cmd in (conf if r%2==0 else conf[::-1]):
        k=[subprocess.Popen(cmd.format(p=p,s=int(sec+4)).split(),cwd=R+'work/s/eas')] if cmd!='-' else []
        time.sleep(2.5); log.read(); a=snap(); t0=time.time(); clk=[]; tm=[]
        while time.time()-t0<sec:
            time.sleep(0.5); clk.append([int(open(f'/sys/devices/system/cpu/cpufreq/policy{i}/scaling_cur_freq').read())/1000 for i in(0,3,7)]); tm.append(temp())
        d=(time.time()-t0)*1e9; b=snap(); x=re.sub(r'\x1b\[[0-9;]*m','',log.read())
        fps=[float(v) for v in re.findall(r'\[stats\][^\n]*?([\d.]+) fps',x)]
        v=[sum(fps)/max(1,len(fps))]+[100*(b[q]-a[q])/d for q in('workers','workers line','renderer line','tables line','rest line')]+[sum(c[i] for c in clk)/len(clk) for i in range(3)]+[sum(tm)/len(tm)]
        T[on].append(v); print('%-9s'%on,'%.2f fps  workers run %.0f%% in line %.0f%%  renderer in line %.1f%%  tables %.0f%%  others %.0f%%  clocks %.0f %.0f %.0f  %.1f C'%tuple(v),flush=True)
        for q in k: q.wait()
print('--')
for on,_ in conf:
    v=[sum(c)/len(c) for c in zip(*T[on])]; print('%-9s'%on,'%.2f fps  workers run %.0f%% in line %.0f%%  renderer in line %.1f%%  tables %.0f%%  others %.0f%%  clocks %.0f %.0f %.0f  %.1f C'%tuple(v))
