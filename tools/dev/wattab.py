"""wattab.py: as capab.py, with the power taken from the battery (charger detached) and the hottest sensor.
capab.py <test> <s per part> <rounds> <label=policy3:1171200,policy7:...> ...: fps, GPU and heat of the running scene with lower clock limits (heat.cap) by turns; "-" = none"""
import sys,os,re,glob,time,collections,statistics
S='work/s/'; n,sec,rounds=sys.argv[1],float(sys.argv[2]),int(sys.argv[3]); conf=[a.split('=',1) for a in sys.argv[4:]]
log=open(''+open(S+n+'.log').read().strip(),errors='replace'); res=collections.defaultdict(list)
rd=lambda p:int(open(p).read())
B='/sys/class/power_supply/battery/'; Z=glob.glob('/sys/class/thermal/thermal_zone*/temp')
def hot():
    v=[]
    for z in Z:
        try: v.append(rd(z))
        except OSError: pass
    return max(v)/1000
for r in range(rounds):
    for name,c in conf:
        open(S+'heat.cap.n','w').write('' if c=='-' else ''.join(x.replace(':',' ')+'\n' for x in c.split(','))); os.replace(S+'heat.cap.n',S+'heat.cap')
        time.sleep(4); log.seek(0,2); lim=collections.defaultdict(list); t=time.time()
        while time.time()-t<sec:
            for k in('policy3','policy7'): lim[k].append(rd('/sys/devices/system/cpu/cpufreq/%s/scaling_max_freq'%k)/1000)
            lim['W'].append(-rd(B+'current_now')*rd(B+'voltage_now')/1e12); lim['hot'].append(hot()); lim['fan'].append(rd('/sys/class/hwmon/hwmon40/pwm1')); time.sleep(1)
        f=[];g=[]
        for l in log.read().split('\n'):
            a=re.search(r'\[stats\] ([\d.]+) fps',l); b=re.search(r'gpu ([\d.]+) Mcycles, ([\d.]+) ms',l)
            if a and b: f.append(float(a[1])); g.append((float(b[1]),float(b[2])))
        if f: res[name].append((statistics.mean(f),statistics.mean(x[0] for x in g),statistics.mean(x[1] for x in g),*(statistics.mean(lim[k]) for k in('policy3','policy7','fan','W','hot'))))
os.remove(S+'heat.cap')
print('fps, GPU Mcycles, GPU ms, limit of the middle cores, of the large core, fan (0-255), W from the battery, hottest C')
for k,v in res.items(): print('%-10s'%k,' '.join('%.1f'%statistics.mean(x) for x in zip(*v)),'| fps',' '.join('%.1f'%x[0] for x in v))
