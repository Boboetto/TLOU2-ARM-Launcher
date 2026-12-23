"""cue3.py <film.rgb> <reference film> <picture numbers,...> [limit s] [difference]: waits until the running film shows a picture like one of those of an earlier film (160x90, 43200 bytes each); prints "go <n> <reference> <difference>" """
import sys,os,time
F,R=sys.argv[1:3]; want=[int(v) for v in sys.argv[3].split(',')]; lim=float(sys.argv[4]) if len(sys.argv)>4 else 300; most=float(sys.argv[5]) if len(sys.argv)>5 else 9
Z=43200
def small(b): return [sum(b[(y*160+x)*3+1] for y in range(Y,Y+10,3) for x in range(X,X+10,3))/16 for Y in range(0,90,10) for X in range(0,160,10)]
with open(R,'rb') as f: refs=[]; [(f.seek(k*Z),refs.append((k,small(f.read(Z))))) for k in want]
t0=time.time(); n=0; best=(999,0,0)
while time.time()-t0<lim:
    m=os.path.getsize(F)//Z if os.path.exists(F) else 0
    if m<=n: time.sleep(0.02); continue
    n=m
    with open(F,'rb') as f: f.seek((n-1)*Z); s=small(f.read(Z))
    for k,r in refs:
        a=sum(s)/len(s)+1; b=sum(r)/len(r)+1; d=sum(abs(p-q) for p,q in zip(s,r))/len(s)/max(b,8)*30
        if d<best[0]: best=(d,n,k)
        if d<most: print('go',n,k,'%.1f'%d,flush=True); sys.exit(0)
print('not seen; nearest: difference %.1f at picture %d for %d'%best,flush=True); sys.exit(1)
