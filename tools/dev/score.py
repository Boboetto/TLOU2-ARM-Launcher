# score.py <stats lines>: averages of the numbers in the statistics, weighted by time
import re,sys
rows=[l for l in open(sys.argv[1],errors='replace') if 'draws' in l]
rows=[r for r in rows if int(re.search(r'draws (\d+)',r)[1])>1200]
pats=[('fps',r'([\d.]+) fps'),('cpu',r'cpu (\d+) idle'),('idle',r'idle (\d+)'),('stall gpu ms',r'by the GPU x[\d.]+ ([\d.]+) ms'),
('stall cpu ms',r'by the CPU x[\d.]+ ([\d.]+) ms'),('buffers again',r'buffers (\d+) again'),('buffers new',r'again (\d+) new'),
('submit ms',r'submit x\d+ ([\d.]+) ms'),('protect n',r'protect x(\d+)'),('protect ms',r'protect x\d+ ([\d.]+) ms'),
('faults n others',r'fault x\d+ [\d.]+ ms, others x(\d+)'),('faults ms others',r'fault x\d+ [\d.]+ ms, others x\d+ ([\d.]+)'),
('kernel ms',r'in the kernel ([\d.]+)'),('cleaned MiB',r'cleaned ([\d.]+)'),('walks ahead',r'walks (\d+) ahead'),('walks',r'ahead (\d+) now')]
out=[]
for name,p in pats:
    v=[float(m[1]) for m in (re.search(p,r) for r in rows) if m]
    if v:
        if name=='fps': out.append(f'fps {len(v)/sum(1/x for x in v):.2f} ({min(v):.2f}-{max(v):.2f}, {len(v)} samples)')
        else: out.append(f'{name} {sum(v)/len(v):.1f}')
print(' | '.join(out))
w={}
for r in rows:
    for m in re.finditer(r'(\w+\.cpp:\d+) x([\d.]+) \(skipped [\d.]+\) submit [\d.]+ wait ([\d.]+)',r):
        a=w.setdefault(m[1],[0,0]); a[0]+=float(m[2]); a[1]+=float(m[3])
print('waits:',' | '.join(f'{k} x{a/len(rows):.1f} {b/len(rows):.1f} ms' for k,(a,b) in sorted(w.items(),key=lambda i:-i[1][1]) if b/len(rows)>=0.3))
