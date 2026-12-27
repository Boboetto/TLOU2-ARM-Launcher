# idle.py <s>: how often each core went into its deep sleep (waking takes 1.3-1.9 ms), and how busy it was
import sys,time
def snap():
    r={}
    for c in range(8):
        b=f'/sys/devices/system/cpu/cpu{c}/cpuidle/state'
        r[c]=[int(open(f'{b}{s}/{n}').read()) for s in(0,1) for n in('usage','time')]+[int(open(b+'1/'+n).read()) for n in('above','below','rejected')]
    return r
a=snap(); t=float(sys.argv[1]); time.sleep(t); b=snap()
print('core  light sleeps/s  time %   deep sleeps/s  time %  too short/s')
for c in range(8):
    d=[y-x for x,y in zip(a[c],b[c])]; print(f'{c:3} {d[0]/t:12.0f} {d[1]/t/1e4:9.1f} {d[2]/t:14.1f} {d[3]/t/1e4:9.1f} {d[4]/t:9.1f}')
