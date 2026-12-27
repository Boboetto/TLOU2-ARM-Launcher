# ut.py <seconds>: time of each thread of the running game in its own code and in the kernel, and how often it gave up the core
import sys,os,time,subprocess
p=subprocess.run(['pgrep','-f','^[^ ]*/shadps4 -g '],capture_output=True,text=True).stdout.split()[0]; w=float(sys.argv[1])
def rd():
    r={}
    for t in os.listdir(f'/proc/{p}/task'):
        try:
            a=open(f'/proc/{p}/task/{t}/stat').read(); n=a[a.index('(')+1:a.rindex(')')]; f=a[a.rindex(')')+2:].split()
            c=[int(l.split()[1]) for l in open(f'/proc/{p}/task/{t}/status') if 'ctxt' in l]; r[t]=(n,int(f[11]),int(f[12]),*c)
        except (OSError,ValueError): pass
    return r
a=rd(); time.sleep(w); b=rd(); R=[]
for t in b:
    if t in a: R.append((*[(y-x)/w for x,y in zip(a[t][1:],b[t][1:])],b[t][0]))
R.sort(key=lambda r:-(r[0]+r[1])); print('own %  kernel %  rests/s  pushed out/s')
for r in R[:26]: print(f'{r[0]:5.1f} {r[1]:6.1f} {r[2]:8.0f} {r[3]:8.0f}  {r[4]}')
print(f'{sum(r[0] for r in R):5.1f} {sum(r[1] for r in R):6.1f} {sum(r[2] for r in R):8.0f} {sum(r[3] for r in R):8.0f}  all')
