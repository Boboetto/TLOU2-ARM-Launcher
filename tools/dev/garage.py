"""garage.py <film.rgb> <lod file> <dump dir> [seconds]: waits in the live film for the empty view of the garage (Ellie at the table),
then changes the detail level 1 / 1.5 every 1.5 s there, and at last asks for a dump of one frame of that view."""
import sys,os,time
Z=43200; film,lod,dump=sys.argv[1:4]; end=time.time()+float(sys.argv[4] if len(sys.argv)>4 else 400)
def sig(b): return [sum(b[((y*10+5)*160+x*10+5)*3:((y*10+5)*160+x*10+5)*3+3]) for y in range(9) for x in range(16)]
h=open('/home/armada/Progetti/TLOU2-ARM/work/light/rd4.rgb','rb'); h.seek(2832*Z); ref=sig(h.read(Z))
while not os.path.exists(film) and time.time()<end: time.sleep(1)
f=open(film,'rb'); seen=0; level='1.5'; last=0; dumped=False
while time.time()<end and not dumped:
    n=os.path.getsize(film)//Z
    if n<1: time.sleep(.3); continue
    f.seek((n-1)*Z); b=f.read(Z)
    if len(b)<Z: continue
    d=sum(abs(p-q) for p,q in zip(sig(b),ref))/144
    # the bright lamp alone tells the view, whatever else appears in it
    lamp=d<14 or (seen and d<60)
    if lamp and time.time()-last>=1.5:
        seen+=1; last=time.time()
        if seen==7:
            open(dump+'/go','w').close(); print('dump asked at frame',n,'level',level,'distance %.1f'%d); dumped=True; break
        level='1' if level=='1.5' else '1.5'; open(lod,'w').write(level+'\n'); print('frame',n,'level',level,'distance %.1f'%d,flush=True)
    time.sleep(.1)
print('end')
