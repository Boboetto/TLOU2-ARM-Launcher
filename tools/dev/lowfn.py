# samples per thread in game functions of an address range (leaf or below); usage: lowfn.py x.scr lo hi
import sys,re,collections
lo,hi=int(sys.argv[2],16),int(sys.argv[3],16)
h=None;st=[];n=collections.Counter();leaf=collections.Counter();inn=collections.Counter();top=collections.Counter();fn=collections.Counter()
def done():
    if not h or 'cpu-clock' not in h: return
    t=re.match(r'(.*?)\s+\d+\s',h); t=t.group(1).strip() if t else h[:16]
    n['all']+=1;n[t]+=1
    fs=[int(m.group(1),16) for s in st for m in [re.search(r'\bF_([0-9a-f]+)\(',s)] if m]
    if fs and lo<=fs[0]<hi: leaf[t]+=1; leaf['all']+=1; fn[fs[0]]+=1
    low=[i for i,f in enumerate(fs) if lo<=f<hi]
    if low:
        inn[t]+=1; inn['all']+=1; i=low[-1]; top[tuple('%x'%f for f in fs[i:i+3])]+=1
for l in open(sys.argv[1],errors='replace'):
    if l[0] not in ' \t\n' or re.match(r'\s*\S+.*\[\d+\] ',l): done(); h=l; st=[]
    elif l.strip(): st.append(l.strip())
done()
for t,c in inn.most_common(8): print('%-22s %6d samples, leaf in range %5.1f%%, below %5.1f%%'%(t,n[t],100*leaf[t]/n[t],100*c/n[t]))
print([('%x'%f,'%.2f%%'%(100*c/n['all'])) for f,c in fn.most_common(14)])
for k,c in top.most_common(12): print('%.2f%%'%(100*c/n['all']),' < '.join(k))
