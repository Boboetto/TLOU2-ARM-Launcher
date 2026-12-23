"""pm.py <folder> <bad frame> [frames around]: the memory each draw of the loading screen reads, bad frame against the one before"""
import sys,re,struct
D,n=sys.argv[1],int(sys.argv[2])
def load(k):
    w=open(f'{D}/{k:06}.bin','rb').read(); w=struct.unpack('<%dI'%(len(w)//4),w); out=[]; cur=[]
    for l in open(f'{D}/{k:06}.txt'):
        m=re.match(r'(reads|indices) (\w+) memory (\d+) at (\d+)',l)
        if m: cur.append((m[1],m[2],w[int(m[4]):int(m[4])+int(m[3])]))
        elif l.startswith(('draw','dispatch')):
            t=re.findall(r'[Ts](\w+):(\d+x\d+)',l); out.append((l.split()[0]+' '+' '.join(x for x,_ in t[-3:]),cur)); cur=[]
        elif l.startswith('changed'): out.append((l.strip(),[]))
    return out
f=lambda u: struct.unpack('<f',struct.pack('<I',u))[0]
def show(ws): return ' '.join('%.4g'%f(x) if 0x30000000<(x&0x7fffffff)<0x4c000000 else '%x'%x for x in ws)
for k in [int(x) for x in sys.argv[2:]]:
    print('=====',k)
    for name,mem in load(k):
        print(name)
        for kind,a,ws in mem:
            print('   ',kind,a,len(ws),show(ws[:60]))
