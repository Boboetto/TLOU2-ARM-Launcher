"""halves.py <name> <from s> <seconds> <out.mp4>: a film with calculated pictures (SHADPS4_BETWEEN_SHOTS=film and rec.py) as a comparison, one above the other,
each picture for as long as the screen showed it: only the pictures of the game, and with those in between"""
import sys,subprocess
F='work/film/'; n,a,secs,out=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]),sys.argv[4]
T=[float(l)/1000 for l in open(F+n+'.times')]; W,H=960,540; size=W*H*3//2
# calculated ones come right before the picture of the game: pairs, by the short step between them
i=0; pairs=[]
while i+1<len(T):
    if T[i+1]-T[i]<0.02 and (i+2>=len(T) or T[i+2]-T[i+1]>T[i+1]-T[i]): pairs.append((i,i+1,T[i+1])); i+=2
    else: i+=1
print(len(T),'pictures,',len(pairs),'pairs')
start=T[0]+a; P=[p for p in pairs if start-0.5<=p[2]<=start+secs+0.5]
right=[];left=[]
for k,(b,g,t) in enumerate(P):
    step=min(0.1,max(0.02,(t-P[k-1][2]) if k else 0.055)); right+=[(t,b),(t+step/2,g)]; left.append((t,g))
print('real %.1f, with those between %.1f pictures a second'%(len(left)/(P[-1][2]-P[0][2]),len(right)/(P[-1][2]-P[0][2])))
first=P[0][0]; last=P[-1][1]
de=subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-i',F+n+'.h264','-vf',f"select='between(n,{first},{last})',crop={W}:{H}:0:0,format=yuv420p",'-fps_mode','passthrough','-f','rawvideo','-'],stdout=subprocess.PIPE)
font='/usr/share/fonts/google-noto-vf/NotoSans[wght].ttf'
import glob
font=next(iter(glob.glob('/usr/share/fonts/**/NotoSans*Bold.ttf',recursive=True)+glob.glob('/usr/share/fonts/**/*Sans-Bold.ttf',recursive=True)+glob.glob('/usr/share/fonts/**/*Sans*.ttf',recursive=True)),'')
text=lambda s:f"drawtext=fontfile='{font}':text='{s}':x=20:y=18:fontsize=26:fontcolor=white:box=1:boxcolor=black@0.55:boxborderw=8"
en=subprocess.Popen(['nice','-n','10','ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','yuv420p','-s',f'{W}x{H*2}','-r','60','-i','-','-vf',f"split[a][b];[a]crop={W}:{H}:0:0,{text('Solo i fotogrammi del gioco')}[c];[b]crop={W}:{H}:0:{H},{text('Con le immagini intermedie')}[d];[c][d]vstack",'-c:v','libx264','-preset','veryfast','-crf','21','-pix_fmt','yuv420p','-movflags','+faststart',out],stdin=subprocess.PIPE)
buf={}; nxt=first
def get(i):
    global nxt
    while nxt<=i: buf[nxt]=de.stdout.read(size); buf.pop(nxt-8,None); nxt+=1
    return buf[i]
def planes(p): y=W*H; q=y//4; return p[:y],p[y:y+q],p[y+q:]
l=r=0; t=P[0][2]
while t<P[-1][2] and t<start+secs:
    while r+1<len(right) and right[r+1][0]<=t: r+=1
    while l+1<len(left) and left[l+1][0]<=t: l+=1
    A=planes(get(right[r][1])) if right[r][1]>=left[l][1] else None; B=planes(get(left[l][1])); A=A or planes(get(right[r][1]))
    en.stdin.write(b''.join(x for u,v in zip(B,A) for x in (u,v))); t+=1/60
en.stdin.close(); en.wait(); de.kill()
