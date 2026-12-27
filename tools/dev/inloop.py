# share of worker samples whose leaf is in the job loop or in the idle wait itself (no job running), by thread
import sys,re,collections
h=None;st=[];c=collections.Counter();n=collections.Counter()
def done():
    if not h or 'NdJobWorker' not in h or 'cpu-clock' not in h: return
    t=h.split()[1]; n[t]+=1
    job=any('F_16e4620' in s for s in st)
    first=next((s for s in st if 'F_' in s),'')
    k='idle wait' if st and 'rx_idle_wait' in st[0] else 'job loop' if 'F_16c6b80' in first else 'job taking' if 'F_16e4620' in first else 'job'
    c[t,k]+=1
for l in open(sys.argv[1],errors='replace'):
    if l[0] not in ' \t\n' or re.match(r'\s*\S+.*\[\d+\] ',l): done(); h=l; st=[]
    elif l.strip(): st.append(l.strip())
done()
for t in n: print(t,n[t],{k:'%.1f%%'%(100*v/n[t]) for (a,k),v in c.items() if a==t})
