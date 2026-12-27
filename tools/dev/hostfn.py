# hostfn.py <x.scr>: which of our functions the game's workers call (samples below the bridge), and what runs inside
import sys,re,collections
top=collections.Counter(); leaf=collections.Counter(); nb=n=0
def done(h,st):
    global nb,n
    if not h or 'NdJobWorker' not in h or 'cpu-clock' not in h: return
    n+=1
    for i,s in enumerate(st):
        if 'guestcpu_host_call' in s or 'NativeHostCall' in s or 'HostLookup' in s:
            nb+=1; k=st[i-1] if i else '(bridge itself) '+s
            if i and 'wrap' in k and i>1: k=st[i-2]+'  <wrap'
            top[k[:110]]+=1; leaf[st[0][:90]]+=1; return
h=None; st=[]
for l in open(sys.argv[1],errors='replace'):
    if l[0] not in ' \t\n': done(h,st); h=l; st=[]
    elif l.strip():
        p=l.split(None,1); st.append(re.sub(r'\+0x[0-9a-f]+ \(.*','',p[1].strip()) if len(p)>1 else p[0])
done(h,st)
print(n,'samples of workers,',nb,'below the bridge (%.1f %%)'%(100*nb/max(1,n)))
for k,v in top.most_common(28): print('%5.2f %% %s'%(100*v/n,k))
print('leaf'); 
for k,v in leaf.most_common(22): print('%5.2f %% %s'%(100*v/n,k))
