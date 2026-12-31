"""still_move.py <test> <s still> <steps file>: fps, drawing thread, GPU, clock limits, heat and fan of the running scene, first standing, then moving"""
import sys,os,re,time,glob,shutil,statistics as st
S='work/s/'; n,still,steps=sys.argv[1],float(sys.argv[2]),sys.argv[3]
log=open(''+open(S+n+'.log').read().strip(),errors='replace'); rd=lambda p:int(open(p).read())
secs=sum(float(l.split()[1]) for l in open(steps) if l.strip())/1000; Z=glob.glob('/sys/class/thermal/thermal_zone*/temp'); buf=''
def hot():
    v=[]
    for z in Z:
        try: v.append(rd(z))
        except OSError: pass
    return max(v)/1000
def part(name,sec):
    global buf
    log.seek(0,2); buf=''; t=time.time(); m=[]
    while time.time()-t<sec:
        time.sleep(1); m.append((hot(),rd('/sys/class/hwmon/hwmon40/pwm1'),rd('/sys/devices/system/cpu/cpufreq/policy3/scaling_max_freq')/1000)); buf+=log.read()
    r=[]
    for l in buf.split('\n'):
        a=re.search(r'\[stats\] ([\d.]+) fps.*?cpu (\d+)',l); d=re.search(r'draws (\d+)',l); g=re.search(r'gpu ([\d.]+) Mcycles, ([\d.]+) ms',l)
        if a and g: r.append((float(a[1]),int(a[2]),int(d[1]),float(g[1]),float(g[2])))
    if r: print('%-7s fps mean %.1f lowest %.1f highest %.1f | renderer %.0f ms draws %.0f gpu %.1f Mcycles %.1f ms | hottest mean %.1f max %.1f fan %.0f middle cores %.0f MHz'%(name,st.mean(x[0] for x in r),min(x[0] for x in r),max(x[0] for x in r),*(st.mean(x[i] for x in r) for i in(1,2,3,4)),st.mean(x[0] for x in m),max(x[0] for x in m),*(st.mean(x[i] for x in m) for i in(1,2)))); print('   ',' '.join('%.0f'%x[0] for x in r),flush=True)
part('still',still); shutil.copy(steps,S+'press.n'); os.replace(S+'press.n',S+'press'); part('moving',secs)
