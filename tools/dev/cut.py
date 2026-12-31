"""cut.py clip <out> <take> <from s> <length s> <title> [subtitle]: a piece of a take (rec.py) at 1920x1080 and 60 pictures a second, at its real speed, with the measured fps, temperature and watts in the upper right corner
cut.py card <out> <length s> <line>|<line>...: a black card with text; cut.py launcher <out> <file> <from> <length> <title> [subtitle]
cut.py join <out> <piece>...: the film"""
import sys,os,bisect,subprocess,statistics as st
from PIL import Image,ImageDraw,ImageFont
R=os.environ.get('ROOT',os.path.expanduser('~/Progetti/TLOU2-ARM/work/')); F=R+'film/'; E=F+'edit/'; FD=os.environ.get('FONTS',R+'launcher/launcher/assets/fonts/')
def font(size,bold=False): return ImageFont.truetype(os.environ['BOLD' if bold else 'FONT'],size)
def text(d,xy,s,f,fill=(255,255,255,255),anchor='la'):
    d.text((xy[0]+2,xy[1]+2),s,font=f,fill=(0,0,0,150),anchor=anchor); d.text(xy,s,font=f,fill=fill,anchor=anchor)
def meter(path,fps,temp,watt):
    im=Image.new('RGBA',(1920,1080),(0,0,0,0)); d=ImageDraw.Draw(im); x0,y0,x1,y1=1590,36,1884,214
    d.rounded_rectangle((x0,y0,x1,y1),14,fill=(8,12,14,165),outline=(255,255,255,40),width=1); b,s=font(46,True),font(26)
    for i,(v,u) in enumerate(((fps,'fps'),(temp,'°C'),(watt,'W'))):
        y=y0+34+i*54; d.text((x1-88,y),v,font=b,fill=(255,255,255,255),anchor='rm'); d.text((x1-74,y+4),u,font=s,fill=(200,206,208,255),anchor='lm')
    im.save(path,compress_level=1)
def caption(path,title,sub):
    im=Image.new('RGBA',(1920,1080),(0,0,0,0)); d=ImageDraw.Draw(im); text(d,(72,960),title,font(44,True),anchor='lm')
    if sub: text(d,(72,1010),sub,font(28),fill=(214,220,222,255),anchor='lm')
    im.save(path)
def ff(*a): subprocess.run(['nice','-n','10','ffmpeg','-hide_banner','-loglevel','error','-y',*a],check=True)
OUT=['-r','60','-c:v','libx264','-preset','fast','-threads',os.environ.get('THREADS','0'),'-crf','17','-pix_fmt','yuv420p','-c:a','aac','-b:a','256k','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-ar','48000','-ac','2','-video_track_timescale','60000']
def fades(n): return 'fade=t=in:d=0.35,fade=t=out:st=%.2f:d=0.35'%(n-0.35),'afade=t=in:d=0.35,afade=t=out:st=%.2f:d=0.35'%(n-0.35)
def clip(out,take,a,n,title,sub=''):
    T=[float(l)/1000 for l in open(F+take+'.times')]; M=[l.split() for l in open(F+take+'.meter')]; mt=[float(m[0]) for m in M]; t0=T[0]+a; D=E+out+'.d/'; os.makedirs(D,exist_ok=True); L=[]; allf=[]
    for i in range(int(n*2)+1):
        t=t0+i*0.5; k=bisect.bisect(T,t+0.5)-bisect.bisect(T,t-0.5); m=M[max(0,min(len(M)-1,bisect.bisect(mt,t)-1))]; allf.append((k,float(m[1]),float(m[2])))
        meter(D+'%03d.png'%i,str(k),'%.0f'%float(m[1]),'%.1f'%float(m[2])); L.append("file '%s'\nduration 0.5"%(D+'%03d.png'%i))
    open(D+'l.txt','w').write('\n'.join(L)+'\n'); caption(D+'t.png',title,sub); v,s=fades(n)
    # every 1/60 s the picture that was the newest one then: the real speed, hitches included
    dec=subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-r','30','-i',F+take+'.h264','-vf','crop=960:540:0:0','-fps_mode','passthrough','-pix_fmt','yuv420p','-f','rawvideo','-'],stdout=subprocess.PIPE)
    size=960*540*3//2; snd=float(open(F+take+'.snd').read()); pcm=open(F+take+'.pcm','rb'); start=int((t0-snd)*48000); assert start>=0
    pcm.seek(start*4); sound=pcm.read(int(n*48000)*4); open(D+'a.pcm','wb').write(sound)
    enc=subprocess.Popen(['nice','-n','10','ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','yuv420p','-s','960x540','-r','60','-i','-','-f','s16le','-ar','48000','-ac','2','-i',D+'a.pcm','-f','concat','-safe','0','-i',D+'l.txt','-loop','1','-framerate','60','-t',str(n),'-i',D+'t.png','-filter_complex',
       '[0:v]scale=1920:1080:flags=lanczos,cas=0.35,format=yuv420p[g];[3:v]format=rgba,fade=t=in:st=0.4:d=0.4:alpha=1,fade=t=out:st=%.1f:d=0.5:alpha=1[c];[g][2:v]overlay=eof_action=repeat[m];[m][c]overlay=eof_action=pass,%s[v];[1:a]apad,%s,%s[s]'%(min(n-0.6,5),v,gain(sound),s),'-map','[v]','-map','[s]','-t',str(n),*OUT,E+out+'.mp4'],stdin=subprocess.PIPE)
    k=-1; pic=None
    for i in range(int(n*60)):
        want=max(0,bisect.bisect(T,t0+i/60)-1)
        while k<want:
            new=dec.stdout.read(size)
            if len(new)<size: break
            pic=new; k+=1
        enc.stdin.write(pic)
    enc.stdin.close(); assert enc.wait()==0; dec.kill()
    print(out,'fps %.1f (%d-%d), %.0f C, %.1f W'%(st.mean(x[0] for x in allf),min(x[0] for x in allf),max(x[0] for x in allf),st.mean(x[1] for x in allf),st.mean(x[2] for x in allf)))
def gain(pcm):
    import array,math
    a=array.array('h'); a.frombytes(pcm[:len(pcm)//4*4]); x=a[::16]; rms=20*math.log10(max(1,math.sqrt(sum(v*v for v in x)/max(1,len(x))))/32768); return 'volume=%.1fdB,alimiter=limit=0.9'%max(0,min(24,-27-rms))
def card(out,n,lines):
    im=Image.new('RGB',(1920,1080),(6,9,10)); d=ImageDraw.Draw(im); ls=lines.split('|'); y=540-(len(ls)-1)*36
    for i,l in enumerate(ls): d.text((960,y+i*72),l,font=font(58 if i==0 else 36,i==0),fill=(238,240,240) if i==0 else (178,186,188),anchor='mm')
    im.save(E+out+'.png'); v,s=fades(n)
    ff('-loop','1','-t',str(n),'-i',E+out+'.png','-f','lavfi','-t',str(n),'-i','anullsrc=r=48000:cl=stereo','-vf',v,*OUT,E+out+'.mp4')
def launcher(out,file,a,n,title,sub=''):
    im=Image.new('RGBA',(1920,1080),(0,0,0,0)); d=ImageDraw.Draw(im); b,m=font(46,True),font(30); w=max(d.textlength(title,b),d.textlength(sub,m)) # the launcher has its own words at the left
    d.rounded_rectangle((1920-72-w-44,872,1884,1000),14,fill=(8,12,14,205),outline=(255,255,255,40)); d.text((1862-w-14,916),title,font=b,fill=(255,255,255),anchor='lm'); d.text((1862-w-14,966),sub,font=m,fill=(214,220,222),anchor='lm'); im.save(E+out+'.png')
    v,s=fades(n); at=float(os.environ.get('SOUND','0'))
    ff('-r','30','-i',file,'-f','s16le','-ar','48000','-ac','2','-ss',str(at),'-t',str(n),'-i',F+'fi0.pcm','-loop','1','-framerate','60','-t',str(n),'-i',E+out+'.png','-filter_complex','[0:v]crop=1920:1080:0:0,trim=start=%s:duration=%s,setpts=PTS-STARTPTS,fps=60,format=yuv420p[g];[2:v]format=rgba,fade=t=in:st=0.3:d=0.4:alpha=1,fade=t=out:st=%.1f:d=0.4:alpha=1[c];[g][c]overlay=eof_action=pass,%s[v];[1:a]apad,%s,%s[s]'%(a,n,n-0.5,v,gain(open(F+'fi0.pcm','rb').read()[24*192000:46*192000]),s),'-map','[v]','-map','[s]','-t',str(n),*OUT,E+out+'.mp4')
def join(out,*p):
    open(E+'join.txt','w').write(''.join("file '%s.mp4'\n"%(E+x) for x in p)); ff('-f','concat','-safe','0','-i',E+'join.txt','-c','copy','-movflags','+faststart',out)
a=sys.argv[2:]
{'clip':lambda:clip(a[0],a[1],float(a[2]),float(a[3]),*a[4:]),'card':lambda:card(a[0],float(a[1]),a[2]),'launcher':lambda:launcher(a[0],a[1],float(a[2]),float(a[3]),*a[4:]),'join':lambda:join(*a)}[sys.argv[1]]()
