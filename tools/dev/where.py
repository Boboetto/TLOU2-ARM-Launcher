"""where.py <seconds> [thread name parts, default VkRec GpuComm GpuSche]: samples every 4 ms where threads of the game sleep in the kernel; lists stays of 60 ms and more and the share of each place"""
import sys,os,time,collections,subprocess
secs=float(sys.argv[1]); want=sys.argv[2:] or ['VkRec','GpuComm','GpuSche']
P=subprocess.run(['pgrep','-f','^[^ ]*/shadps4 -g '],capture_output=True,text=True).stdout.split()[0]
T=[]
for t in os.listdir('/proc/%s/task'%P):
    n=open('/proc/%s/task/%s/comm'%(P,t)).read().strip()
    if any(w in n for w in want): T.append((t,n))
fs=[(n,open('/proc/%s/task/%s/wchan'%(P,t)),open('/proc/%s/task/%s/stat'%(P,t))) for t,n in T]
cnt=[collections.Counter() for _ in fs]; cur=[None]*len(fs); since=[0]*len(fs); longs=[]; end=time.time()+secs; k=0
try:
    while time.time()<end:
        now=time.time(); k+=1
        for i,(n,w,s) in enumerate(fs):
            w.seek(0); s.seek(0); a=w.read().strip(); b=s.read().rsplit(')',1)[1].split()[0]
            c=(b if a=='0' else a)
            cnt[i][c]+=1
            if c!=cur[i]:
                if cur[i] not in (None,'R') and now-since[i]>0.06: longs.append((since[i],now-since[i],n,cur[i]))
                cur[i]=c; since[i]=now
        time.sleep(0.004)
except (OSError,ValueError): print('the game ended')
for i,(n,_,_) in enumerate(fs): print(n,' '.join('%s %.0f%%'%(a,100*c/k) for a,c in cnt[i].most_common(7)))
for t,d,n,w in sorted(longs,key=lambda x:-x[1])[:30]: print(time.strftime('%T',time.localtime(t)),'%.0f ms'%(d*1000),n,w)
