# gf.py <game address>...: start and end of the function of the game an address lies in
import bisect,re,sys
L=set()
for n in ('rx.nm','rxgame.nm'):
    for l in open('work/s/'+n):
        m=re.search(r'\d+F_([0-9a-f]+)E?',l)
        if m: L.add(int(m[1],16))
L=sorted(L)
for a in sys.argv[1:]:
    i=bisect.bisect_right(L,int(a,16))-1; print('%x %x'%(L[i],L[i+1]))
