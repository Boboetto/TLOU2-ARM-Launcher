# cpcore.py <x.scr> <function>...: on which cores the samples below these functions stand (game workers)
import sys,re,collections
want=sys.argv[2:]; res={w:collections.Counter() for w in want+['all']}; cur=None; st=[]
def flush():
    if cur is None or not st: return
    res['all'][cur]+=1
    for w in want:
        if w in st: res[w][cur]+=1
for l in open(sys.argv[1],errors='replace'):
    if l[0] not in ' \t\n':
        flush(); st=[]; cur=None
        m=re.match(r'NdJobWorkerThre\S*\s+\d+\s+\[(\d+)\]',l)
        if m and 'cpu-clock' in l: cur=int(m[1])
    elif l=='\n': flush(); st=[]; cur=None
    else:
        m=re.match(r'\s*[0-9a-f]+ (?:rx_guest::)?(\w+)',l)
        if m: st.append(m[1])
flush()
for w,c in res.items():
    n=sum(c.values()); print('%-12s %5d samples; %% on core '%(w,n),' '.join('%d:%2.0f'%(k,100*c[k]/max(n,1)) for k in range(8)))
