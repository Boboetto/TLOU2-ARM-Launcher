# cores.py <pid> [seconds]: how busy each core and each kind of thread is
import sys,time,os
p=sys.argv[1]; T=float(sys.argv[2]) if len(sys.argv)>2 else 10
def cores(): return {l.split()[0]:list(map(int,l.split()[1:9])) for l in open('/proc/stat') if l.startswith('cpu') and l[3]!=' '}
def th():
    r={}
    for t in os.listdir(f'/proc/{p}/task'):
        try: s=open(f'/proc/{p}/task/{t}/stat').read(); f=s[s.rindex(')')+2:].split(); r[t]=(s[s.index('(')+1:s.rindex(')')],int(f[11])+int(f[12]))
        except OSError: pass
    return r
a,ta=cores(),th(); time.sleep(T); b,tb=cores(),th()
print(' '.join("%s %.0f%%"%(c[3:],100*(1-(lambda d:(d[3]+d[4])/max(1,sum(d)))([y-x for x,y in zip(a[c],b[c])]))) for c in a))
g={}
for t,(n,v) in tb.items():
    if t in ta: g.setdefault(n,[]).append((v-ta[t][1])/T)
for n,v in sorted(g.items(),key=lambda x:-sum(x[1]))[:12]: print("%-16s x%d total %.0f%% most %.0f%%"%(n,len(v),sum(v),max(v)))
