# freq.py <seconds> <out>: every second, how long the GPU ran at each clock, how long it worked, the clocks of the CPU and the profile
import sys,time,glob,re,subprocess,os
D='/sys/class/devfreq/3d00000.gpu/'; n=int(sys.argv[1]); out=open(sys.argv[2],'w')
def stat():
    r={}
    for l in open(D+'trans_stat'):
        m=re.match(r'[* ]+(\d+):.*\s(\d+)$',l)
        if m: r[int(m[1])//1000000]=int(m[2])
    return r
def busy():
    p=subprocess.run(['pgrep','-f','^[^ ]*/shadps4 -g '],capture_output=True,text=True).stdout.split()
    if not p: return 0
    s={}
    for f in glob.glob(f'/proc/{p[0]}/fdinfo/*'):
        try: t=open(f).read()
        except OSError: continue
        a=re.search(r'drm-client-id:\s*(\d+)',t); b=re.search(r'drm-engine-gpu:\s*(\d+)',t); 
        if a and b: s[a[1]]=int(b[1])
    return sum(s.values())
def temp():
    b=0
    for z in glob.glob('/sys/class/thermal/thermal_zone*/temp'):
        try: b=max(b,int(open(z).read()))
        except (OSError,ValueError): pass
    return b/1000
a,ab,at=stat(),busy(),time.time()
for i in range(n):
    time.sleep(1); b,bb,bt=stat(),busy(),time.time(); w=(bt-at)*1000
    f={k:b[k]-a.get(k,0) for k in b}
    c=[int(open(f'/sys/devices/system/cpu/cpufreq/policy{p}/scaling_cur_freq').read())//1000 for p in (0,3,7)]
    out.write(time.strftime('%H:%M:%S')+' busy %3d%% | '%((bb-ab)/1e4/w)+' '.join(f'{k}:{v*100/w:.0f}%' for k,v in f.items() if v)+f' | cpu {c} | {temp():.0f} C\n'); out.flush(); a,ab,at=b,bb,bt
