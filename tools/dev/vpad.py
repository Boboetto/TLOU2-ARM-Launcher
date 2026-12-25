"""vpad.py <step>...: a virtual Xbox 360 pad for tests. Steps: wait:<s>, until:<file is there>, a|b|start|back[+start]:<s held>, ly:<-32768..32767>:<s>."""
import os,sys,time,struct,fcntl
K={'a':0x130,'b':0x131,'x':0x133,'y':0x134,'lb':0x136,'rb':0x137,'back':0x13a,'start':0x13b,'guide':0x13c,'l3':0x13d,'r3':0x13e}
f=os.open('/dev/uinput',os.O_WRONLY|os.O_NONBLOCK); io=lambda n,v: fcntl.ioctl(f,0x40045500|n,v)
for t in(1,3): io(100,t)
for k in K.values(): io(101,k)
A={0:(-32768,32767),1:(-32768,32767),3:(-32768,32767),4:(-32768,32767),2:(0,255),5:(0,255),16:(-1,1),17:(-1,1)}
for a in A: io(103,a)
mx=[0]*64; mn=[0]*64
for a,(l,h) in A.items(): mn[a]=l; mx[a]=h
os.write(f,struct.pack('80sHHHHi',b'Microsoft X-Box 360 pad',3,0x45e,0x28e,0x110,0)+struct.pack('64i',*mx)+struct.pack('64i',*mn)+bytes(512))
fcntl.ioctl(f,0x5501)
def ev(t,c,v): os.write(f,struct.pack('qqHHi',0,0,t,c,v)); os.write(f,struct.pack('qqHHi',0,0,0,0,0))
time.sleep(1.5)
for s in sys.argv[1:]:
    n,*r=s.split(':'); print(time.strftime('%T'),s,flush=True)
    if n=='wait': time.sleep(float(r[0]))
    elif n=='until':
        while not os.path.exists(r[0]): time.sleep(0.5)
    elif n=='ly': ev(3,1,int(r[0])); time.sleep(float(r[1])); ev(3,1,0)
    else:
        for k in n.split('+'): ev(1,K[k],1)
        time.sleep(float(r[0]))
        for k in n.split('+'): ev(1,K[k],0)
    time.sleep(0.2)
fcntl.ioctl(f,0x5502)
