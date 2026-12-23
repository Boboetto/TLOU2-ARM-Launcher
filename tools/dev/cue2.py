"""cue2.py <film.rgb> <file to create> [limit s]: opening film: waits for the street memory (bright sky), then for the cut to Ellie and Joel close by, and creates the file"""
import sys,os,time
F,go=sys.argv[1],sys.argv[2]; lim=float(sys.argv[3]) if len(sys.argv)>3 else 300; Z=43200; t=time.time(); st=0; c=0
def mean(b,x0,x1,y0,y1):
    p=[b[(y*160+x)*3+k] for y in range(y0,y1,2) for x in range(x0,x1,3) for k in range(3)]; return sum(p)/len(p)
while time.time()-t<lim:
    n=os.path.getsize(F)//Z if os.path.exists(F) else 0
    if n>5:
        with open(F,'rb') as f: f.seek((n-2)*Z); b=f.read(Z)
        sky=mean(b,40,120,0,16); low=mean(b,0,160,60,90); grn=mean(b,125,158,40,60)
        if st==0:
            c=c+1 if sky>170 and low>20 and n>2300 else 0
            if c>=4: st=1; c=0; print('street',n,time.strftime('%T'),round(sky),round(low),flush=True)
        else:
            c=c+1 if sky<150 and low>15 else 0
            if c>=2: open(go,'w').close(); print('go',n,time.strftime('%T'),round(sky),round(low),round(grn)); sys.exit()
    time.sleep(0.12)
print('not seen'); sys.exit(1)
