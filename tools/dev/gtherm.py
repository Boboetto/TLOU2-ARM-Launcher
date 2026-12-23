"""gtherm.py <seconds> <out>: 20 times a second the GPU's clock, its limits, the state of its cooling device and its hottest sensor; prints which state goes with which temperature"""
import sys,time,collections,glob
S=float(sys.argv[1]); D='/sys/class/devfreq/3d00000.gpu/'; T='/sys/class/thermal/'
z=[(open(p+'/type').read().strip(),open(p+'/temp')) for p in glob.glob(T+'thermal_zone*') if open(p+'/type').read().startswith(('gpuss','cpu7'))]
cd=[c for c in glob.glob(T+'cooling_device*') if 'gpu' in open(c+'/type').read()][0]
f={k:open(D+k) for k in('cur_freq','max_freq','min_freq')}; f['state']=open(cd+'/cur_state')
def rd(x): x.seek(0); return int(x.read())
t0=time.time(); r=[]
while time.time()-t0<S:
    v={k:rd(x) for k,x in f.items()}; g={n:rd(x)/1000 for n,x in z}
    r.append((time.time()-t0,v['cur_freq']//1000000,v['max_freq']//1000000,v['min_freq']//1000000,v['state'],max(b for a,b in g.items() if a.startswith('gpuss')),max(b for a,b in g.items() if a.startswith('cpu7')))); time.sleep(0.05)
open(sys.argv[2],'w').write('\n'.join(' '.join('%.2f'%x if isinstance(x,float) else str(x) for x in l) for l in r))
c=collections.defaultdict(list)
for l in r: c[(l[2],l[4])].append(l)
print('(max MHz, cooling state): share, mean clock, GPU sensor min-max, cpu7 max')
for k,l in sorted(c.items()): print(k,'%.0f%%'%(100*len(l)/len(r)),'%.0f MHz'%(sum(x[1] for x in l)/len(l)),'%.0f-%.0f'%(min(x[5] for x in l),max(x[5] for x in l)),'%.0f'%max(x[6] for x in l))
print('means: hottest cpu7 sensor %.1f, GPU sensor %.1f, highest mean of a second %.1f'%(sum(x[6] for x in r)/len(r),sum(x[5] for x in r)/len(r),max(sum(x[6] for x in r[i:i+20])/20 for i in range(max(1,len(r)-20)))))
print('GPU sensor when the limit falls:',[(round(a[0],1),a[5]) for a,b in zip(r,r[1:]) if b[2]<a[2]][:12]); print('and rises:',[(round(b[0],1),b[5]) for a,b in zip(r,r[1:]) if b[2]>a[2]][:12])
