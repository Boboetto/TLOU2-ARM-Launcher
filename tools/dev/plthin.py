"""plthin.py <pass log folder> <seconds>: of every four frames that the recorder keeps in a row, only the third stays (33 MB each)"""
import sys,os,time
D=sys.argv[1]; end=time.time()+float(sys.argv[2]); kept=set()
while time.time()<end:
    t=time.time(); have=sorted(int(f[:6]) for f in os.listdir(D) if f.endswith('.txt') and f[:6].isdigit())
    i=0
    while i<len(have):
        j=i
        while j+1<len(have) and have[j+1]==have[j]+1: j+=1
        run=[x for x in have[i:j+1]]
        if len(run)==4 and t-os.path.getmtime(f'{D}/{run[-1]:06}.txt')>4:
            for x in (run[0],run[1],run[3]):
                for e in ('txt','bin'):
                    p=f'{D}/{x:06}.{e}'
                    if os.path.exists(p): os.remove(p)
        i=j+1
    time.sleep(3)
