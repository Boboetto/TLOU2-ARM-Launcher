"""follow.py <film.rgb> <pass log folder> <seconds> [most]: while somebody else plays: whenever the view has changed and then stands still, asks the emulator (file "want") to keep the lists of that frame; prints film frame and mean colour. Presses nothing."""
import sys,os,time
F,D,secs=sys.argv[1],sys.argv[2],float(sys.argv[3]); most=int(sys.argv[4]) if len(sys.argv)>4 else 50
N=43200
def frame(k):
    with open(F,'rb') as f: f.seek(k*N); b=f.read(N)
    return b
def small(b):  # 16x9 means of the green channel and of red minus blue
    o=[]
    for y in range(0,90,10):
        for x in range(0,160,10):
            g=r=0
            for yy in (y+2,y+7):
                for xx in (x+2,x+7):
                    i=(yy*160+xx)*3; g+=b[i+1]; r+=b[i]-b[i+2]
            o+= [g/4,r/4]
    return o
def dist(a,b): return sum(abs(p-q) for p,q in zip(a,b))/len(a)
end=time.time()+secs; kept=None; before=None; n=0; last=-1
while time.time()<end and n<most:
    time.sleep(0.4)
    k=os.path.getsize(F)//N-1
    if k<=last or k<0: continue
    last=k; s=small(frame(k))
    if before is not None and dist(s,before)<2.0 and (kept is None or dist(s,kept)>5.0):
        open(D+'/want','w').close(); kept=s; n+=1
        b=frame(k); m=[sum(b[c::3])/14400 for c in range(3)]
        print(time.strftime('%H:%M:%S'),'film',k,'colour %.0f %.0f %.0f'%tuple(m),flush=True)
    before=s
