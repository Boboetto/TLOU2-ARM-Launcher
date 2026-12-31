"""cuts.py <film.h264> <w> <h> [out folder]: a film with a calculated picture before each picture of the game (SHADPS4_BETWEEN_SHOTS=1 and rec.py):
at each jump of the camera the calculated one must be like one of its neighbours; elsewhere it should lie between them"""
import sys,subprocess,os
f,w,h=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); o=sys.argv[4] if len(sys.argv)>4 else None
W,H=96,54; p=subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-i',f,'-vf',f'crop={w}:{h}:0:0,scale={W}:{H}:flags=area,format=gray','-fps_mode','passthrough','-f','rawvideo','-'],capture_output=True).stdout
n=len(p)//(W*H); F=[p[i*W*H:(i+1)*W*H] for i in range(n)]
d=lambda a,b:sum(abs(x-y) for x,y in zip(a,b))/max(1,sum(max(x,y) for x,y in zip(a,b)))
D=[d(F[i],F[i+1]) for i in range(n-1)]
# which of the two is the calculated one: the picture before a jump is the game's
two=[d(F[i],F[i+2]) for i in range(n-2)]; cuts=[]; i=0
while i<n-2:
    if two[i]>0.3 and max(D[i],D[i+1])>0.25: cuts.append(i); i+=3
    else: i+=1
print(n,'pictures,',len(cuts),'jumps')
for i in cuts:
    v=D[max(0,i-1):i+4]; print('picture %d: steps %s  %s'%(i,' '.join('%.3f'%x for x in v),'clean' if sum(x>0.1 for x in v)==1 else 'MIXED'))
if o and cuts:
    os.makedirs(o,exist_ok=True)
    s='+'.join('between(n\\,%d\\,%d)'%(i-1,i+3) for i in cuts[:12])
    subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-i',f,'-vf',f"select='{s}',crop={w}:{h}:0:0,scale=384:-2,tile=5x{min(12,len(cuts))}",'-frames:v','1',o+'/cuts.jpg'])
