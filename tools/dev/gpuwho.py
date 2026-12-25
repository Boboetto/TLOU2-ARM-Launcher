"""gpuwho.py [seconds]: which programs keep the GPU busy (drm fdinfo), in ms per second and Mcycles per second"""
import os,sys,time,re
def snap():
    out={}
    for p in os.listdir('/proc'):
        if not p.isdigit(): continue
        try: fds=os.listdir(f'/proc/{p}/fdinfo')
        except OSError: continue
        for f in fds:
            try:
                if '/dri/' not in os.readlink(f'/proc/{p}/fd/{f}'): continue
                t=open(f'/proc/{p}/fdinfo/{f}').read()
            except OSError: continue
            i=re.search(r'drm-client-id:\s*(\d+)',t); e=re.search(r'drm-engine-gpu:\s*(\d+)',t); c=re.search(r'drm-cycles-gpu:\s*(\d+)',t)
            if i and e: out[i[1]]=(open(f'/proc/{p}/comm').read().strip(),p,int(e[1]),int(c[1]) if c else 0)
    return out
n=float(sys.argv[1]) if len(sys.argv)>1 else 5
a=snap(); t=time.time(); time.sleep(n); b=snap(); d=time.time()-t; s=0
for k,(name,p,e,c) in sorted(b.items(),key=lambda x:-(x[1][2]-a.get(x[0],(0,0,0,0))[2])):
    if k in a and e>a[k][2]: ms=(e-a[k][2])/1e6/d; s+=ms; print('%-18s %6s %7.1f ms/s %7.1f Mc/s'%(name,p,ms,(c-a[k][3])/1e6/d))
print('sum %.1f ms/s'%s)
