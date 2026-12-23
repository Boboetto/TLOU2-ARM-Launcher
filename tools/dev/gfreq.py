"""gfreq.py [seconds] [step ms]: share of time the GPU spends at each clock, from cur_freq every few ms, and how long the slow phases last"""
import sys,time,collections
S=float(sys.argv[1]) if len(sys.argv)>1 else 8; d=float(sys.argv[2])/1000 if len(sys.argv)>2 else 0.004
f=open('/sys/class/devfreq/3d00000.gpu/cur_freq'); t0=time.time(); r=[]
while time.time()-t0<S: f.seek(0); r.append((time.time()-t0,int(f.read())//1000000)); time.sleep(d)
c=collections.Counter(x for _,x in r); n=len(r); print(n,'samples:',' '.join('%d MHz %.0f%%'%(k,100*v/n) for k,v in sorted(c.items())),'| mean %.0f'%(sum(x for _,x in r)/n))
ph=[]; b=r[0]
for a in r[1:]:
    if a[1]!=b[1]: ph.append((b[1],b[0],(a[0]-b[0])*1000)); b=a
print('phases:',' '.join('%d:%.0f'%(k,l) for k,_,l in ph[:60]))
for k in sorted(c):
    l=[x for q,_,x in ph if q==k]
    if l: print(k,'MHz:',len(l),'phases, mean %.0f ms, longest %.0f'%(sum(l)/len(l),max(l)))
