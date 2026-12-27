# irqs.py <x.tl> [from ms] [n]: the interrupts the game waits for: when queued, after which program, when told
import re,sys
ev=[]
for l in open(sys.argv[1]):
    m=re.search(r'\[tl\] ([\d.]+) (\d+) (.*?) 0x([0-9a-f]+)\s*$',l)
    if m: ev.append((float(m[1]),m[2],m[3],int(m[4],16)))
q=[];done={}
i=0
for k,(t,th,w,a) in enumerate(ev):
    if w=='irq queued':
        aft=[x[3] for x in ev[k+1:k+12] if x[2]=='irq after' and x[1]==th][:4]; q.append([t,a,aft,None])
    elif w=='fence irq':
        for e in q:
            if e[1]==a and e[3] is None: e[3]=t; break
lo=float(sys.argv[2]) if len(sys.argv)>2 else 0; n=int(sys.argv[3]) if len(sys.argv)>3 else 60
last=None; c=0
for t,a,aft,d in q:
    if t<lo: continue
    print('%9.2f (+%5.2f) label %x after %s told %s'%(t,t-(last or t),a,' '.join('%x'%h for h in aft[:2]),'%.2f later'%(d-t) if d else '-')); last=t; c+=1
    if c>=n: break
print(len(q))
