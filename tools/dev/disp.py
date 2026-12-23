# disp.py <hex disp>...: code positions with this 32-bit displacement, with their function
import sys,re,bisect
S='work/s/'
L=set()
for n in ('rx.nm','rxgame.nm'):
    for l in open(S+n):
        m=re.search(r'\d+F_([0-9a-f]+)E?',l)
        if m: L.add(int(m[1],16))
L=sorted(L)
b=open('/home/armada/Progetti/TLOU2-ARM/work/rx/eboot.elf','rb').read()[0x4000:0x4000+0x26b0000]
for a in sys.argv[1:]:
    v=int(a,16).to_bytes(4,'little'); p=b.find(v); r=[]
    while p>=0:
        i=bisect.bisect_right(L,p)-1; r.append('%x(F_%x:%s)'%(p,L[i],b[p-5:p].hex())); p=b.find(v,p+1)
    print(a,len(r),' '.join(r[:40]))
