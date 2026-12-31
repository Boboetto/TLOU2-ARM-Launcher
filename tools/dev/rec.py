"""rec.py <name> <seconds> [steps file]: records the running game (SHADPS4_FILM_PIPE=/var/tmp/film/pipe) with its sound through the chip's encoder,
writes <name>.h264 and <name>.pcm, <name>.times (clock of every frame) and <name>.meter (clock, hottest sensor, watts, fan, battery) into work/film; plays the steps file meanwhile"""
import sys,os,re,time,glob,shutil,subprocess,signal,threading
R=os.path.expanduser('~/Progetti/TLOU2-ARM/'); F=R+'work/film/'; P='/var/tmp/film/pipe'; n,secs=sys.argv[1],float(sys.argv[2]); steps=sys.argv[3] if len(sys.argv)>3 else None
os.makedirs(F,exist_ok=True); w,h,fmt=open(P+'.info').read().split(maxsplit=2); print('source',w,h,fmt.strip(),flush=True)
pix={'B8G8R8A8Unorm':'bgr0','B8G8R8A8Srgb':'bgr0','R8G8B8A8Unorm':'rgb0','R8G8B8A8Srgb':'rgb0','A2R10G10B10UnormPack32':'x2rgb10le'}[fmt.strip()]
rd=lambda p:float(open(p).read())
Z=[z+'/temp' for z in glob.glob('/sys/class/thermal/thermal_zone*')]; B='/sys/class/power_supply/battery/'; U='/sys/class/power_supply/qcom-battmgr-usb/'
def hot():
    v=[]
    for z in Z:
        try: v.append(rd(z))
        except OSError: pass
    return max(x for x in v if x<150000)/1000
def watts():
    # what the console takes: from the charger, less what goes into the battery, plus what comes out of it
    usb=rd(U+'current_now')*rd(U+'voltage_now')/1e12 if rd(U+'online') else 0
    s=open(B+'status').read().strip(); b=abs(rd(B+'current_now')*rd(B+'voltage_now')/1e12)
    return usb-(b if s=='Charging' else -b if s=='Discharging' else 0), s
sink=subprocess.run(['pactl','get-default-sink'],capture_output=True,text=True).stdout.strip()
open(P+'.times','w').close()
ff=subprocess.Popen(['nice','-n','5','taskset','-c','0-2','ffmpeg','-hide_banner','-loglevel','error','-y','-thread_queue_size','16','-probesize','32','-analyzeduration','0','-f','rawvideo','-pix_fmt',pix,'-s',w+'x'+h,'-r','30','-i',P,
 '-vf','scale=out_color_matrix=bt709:out_range=tv,format=nv12,pad=ceil(iw/128)*128:ceil(ih/32)*32','-fps_mode','passthrough','-c:v','h264_v4l2m2m','-b:v','16M','-g','30','-num_capture_buffers','32','-f','h264',F+n+'.h264'],stdin=subprocess.DEVNULL)
# the sound: 48 kHz, two channels, 16 bits; <name>.snd says at what clock time it begins
pa=subprocess.Popen(['parec','-d',sink+'.monitor','--latency-msec=40','--format=s16le','--rate=48000','--channels=2'],stdout=subprocess.PIPE)
def sound():
    first=None
    with open(F+n+'.pcm','wb') as o:
        while b:=pa.stdout.read1(65536):
            if first is None: first=time.time()-len(b)/192000; open(F+n+'.snd','w').write('%.3f'%first)
            o.write(b)
threading.Thread(target=sound,daemon=True).start()
if steps: shutil.copy(steps,R+'work/s/press.n'); os.replace(R+'work/s/press.n',R+'work/s/press')
t=time.time(); m=open(F+n+'.meter','w')
while time.time()-t<secs and ff.poll() is None:
    x,s=watts(); print('%.3f %.1f %.2f %s %s %s'%(time.time(),hot(),x,s,open('/sys/class/hwmon/hwmon40/pwm1').read().strip(),open(B+'capacity').read().strip()),file=m,flush=True); time.sleep(0.5)
ff.send_signal(signal.SIGINT); pa.terminate()
try: ff.wait(15)
except subprocess.TimeoutExpired: ff.kill()
shutil.copy(P+'.times',F+n+'.times'); T=[float(l) for l in open(F+n+'.times')]
print('%s: %d frames in %.1f s, %.1f fps, %d MB'%(n,len(T),(T[-1]-T[0])/1000,(len(T)-1)*1000/(T[-1]-T[0]),os.path.getsize(F+n+'.h264')>>20) if len(T)>2 else 'nothing recorded')
