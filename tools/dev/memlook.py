#!/usr/bin/env python3
"""memlook.py <run stamp>…: memory over the time of a run, and what the pipelines did: built, waited for, longest."""
import re,sys,statistics as st
P='logs/run-%s'
for r in sys.argv[1:]:
    rows=[]
    for l in open(P%r+'.mem.log',errors='replace'):
        m=dict(re.findall(r'(\w+)=(\d+)',l)); t=re.match(r'(\d+):(\d+):(\d+)',l)
        if t and 'avail' in m: rows.append((int(t[1])*3600+int(t[2])*60+int(t[3]),m))
    if not rows: print(r,'no memory log'); continue
    t0=rows[0][0]; print('==',r); g=0
    nxt=0
    for t,m in rows:
        g=int(m.get('gpu_resident',g) or g)
        if t-t0>=nxt: print('%4d s  avail %5s  free %5s  swap %5s  private %5s  gpu %5d'%(t-t0,m['avail'],m['free'],m['swap'],m.get('anon','-'),g)); nxt=t-t0+(10 if t-t0<60 else 30)
    b=w=0; bm=wm=lw=lb=0.0; pre=''; f=[]; stops=[]; seen=False; late=0
    for l in open(P%r+'.out.log',errors='replace'):
        l=re.sub(r'\x1b\[[0-9;]*m','',l)
        if 'Preloaded ' in l: pre=l.split('WarmUp: ')[-1].strip()
        if m:=re.search(r'\[pipelines\] (\d+) built in (\d+) ms \(longest (\d+)\), waited (\d+) times, (\d+) ms \(longest (\d+)\)',l):
            v=list(map(int,m.groups())); b+=v[0]; bm+=v[1]; lb=max(lb,v[2]); w+=v[3]; wm+=v[4]; lw=max(lw,v[5])
        if m:=re.search(r'\[stats\] ([\d.]+) fps.*?draws (\d+)',l):
            if int(m[2])>450: f.append(float(m[1]))
        if m:=re.search(r'\[stop\].*? for (\d+) ms, (\d+) for new',l): stops.append((int(m[1]),int(m[2])))
    print(pre); print('built %d in %d ms (longest %d); waited %d times, %d ms (longest %d)'%(b,bm,lb,w,wm,lw))
    print('stops of the picture: %d, %d ms in all, longest %s; for new effects %d ms'%(len(stops),sum(x for x,_ in stops),max(stops,default='-'),sum(y for _,y in stops)))
    if f: print('in the scene: %.1f fps mean, one in ten below %.1f, %d samples'%(st.mean(f),sorted(f)[len(f)//10],len(f)))
