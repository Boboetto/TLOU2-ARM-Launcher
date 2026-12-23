"""stall.py <film.rgb> <out prefix> [limit s]: waits for stops of the picture of more than 1.2 s (the film file does not grow) and tells which threads work or sleep where meanwhile; the first two get a full stack of every thread"""
import sys,os,time,subprocess,collections
F,out=sys.argv[1:3]; lim=float(sys.argv[3]) if len(sys.argv)>3 else 300; t0=time.time()
def pid():
    p=subprocess.run(['pgrep','-f','^[^ ]*/shadps4 -g '],capture_output=True,text=True).stdout.split(); return p[0] if p else None
def snap(P):
    r={}
    for t in os.listdir('/proc/%s/task'%P):
        try:
            s=open('/proc/%s/task/%s/stat'%(P,t)).read(); a=s.rsplit(')',1)[1].split(); w=open('/proc/%s/task/%s/wchan'%(P,t)).read()
            r[t]=(s[s.index('(')+1:s.rindex(')')],int(a[11])+int(a[12]),a[0] if w=='0' else w)
        except (OSError,ValueError): pass
    return r
def io(P): return dict((l.split(':')[0],int(l.split(':')[1])) for l in open('/proc/%s/io'%P))
def vm(): return {l.split()[0]:int(l.split()[1]) for l in open('/proc/vmstat') if l.split()[0] in ('pswpin','pswpout','pgmajfault','pgscan_direct','pgpgin')}
last=-1; since=time.time(); stacks=0; active=None; seen=0
while time.time()-t0<lim:
    n=os.path.getsize(F) if os.path.exists(F) else 0; now=time.time()
    if n!=last:
        if active and now-since>1.2:
            P=pid(); b=snap(P) if P else {}; s,i0,v0,ts=active; d=now-ts
            rows=sorted(((b[t][1]-s[t][1],s[t][0],s[t][2]) for t in b if t in s),reverse=True)
            print(time.strftime('%T'),'stop of %.1f s at picture %d; over the last %.1f s:'%(now-since,last//43200,d),'; '.join('%s %.0f%% %s'%(nm,c/d,w) for c,nm,w in rows[:14] if c/d>=4))
            i1=io(P); v1=vm(); print('   read %.1f MB (disk %.1f), '%((i1['rchar']-i0['rchar'])/1e6,(i1['read_bytes']-i0['read_bytes'])/1e6),' '.join('%s %d'%(k,v1[k]-v0[k]) for k in v1),flush=True)
        last=n; since=now; active=None
    elif n>43200*100 and not active and now-since>0.35:
        P=pid()
        if P: active=(snap(P),io(P),vm(),now)
    elif active and now-since>1.2 and stacks<2 and seen!=last:
        seen=last; stacks+=1; P=pid()
        with open('%s.stack%d'%(out,stacks),'w') as f: subprocess.run(['timeout','20','eu-stack','-p',P],stdout=f,stderr=subprocess.DEVNULL)
        active=active[:3]+(active[3],)
    time.sleep(0.05)
