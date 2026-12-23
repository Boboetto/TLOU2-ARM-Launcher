#!/usr/bin/env python3
"""hidden.py <frame record> [rows]: per pass target the vertices of all draws and of those that change no pixel (samples passed 0)"""
import sys,re,collections
f=sys.argv[1]; rows=int(sys.argv[2]) if len(sys.argv)>2 else 25
draws=[];d=None
for l in open(f):
    if l.startswith('F pass '):
        w=l.split()
        d={'n':int(w[2]),'kind':w[3],'t':[],'c':[],'idx':0,'inst':0,'s':None,'sh':[x for x in w[4:] if x.startswith('0x')]} if w[3]=='DRAW' else None
        if d: draws.append(d)
        continue
    if d is None: continue
    m=re.search(r'state: indices (\d+) instances (\d+) prim (\d+) \| z test (\d) write (\d) func (\d)',l)
    if m: d['idx'],d['inst'],d['prim'],d['zt'],d['zw'],d['zf']=map(int,m.groups()); continue
    m=re.search(r'samples passed: (\d+)',l)
    if m: d['s']=int(m[1]); continue
    m=re.search(r'(target|colour) (0x[0-9a-f]+) (\d+)x(\d+)x\d+ .*?(\S+) tile',l)
    if m: d['t' if m[1]=='target' else 'c'].append((m[2],int(m[3]),int(m[4]),m[5]))
g=collections.defaultdict(lambda:[0,0,0,0,0,0,0])
for x in draws:
    t=x['t']+x['c']; size=f"{t[0][1]}x{t[0][2]}" if t else '?'
    col=[y for y in x['t'] if not y[3].startswith('D')]
    k=(size,len(col),'zw' if x.get('zw') else '--',x.get('zf',9),'ind' if x['idx']==0 else '')
    v=x['idx']*x['inst']; a=g[k]; a[0]+=1;a[1]+=v;a[4]+=x['s'] or 0
    if x['s']==0: a[2]+=1;a[3]+=v
    elif x['s'] is not None and x['s']<64: a[5]+=1;a[6]+=v
print('size colours depthwrite func | draws kverts | without a pixel: draws kverts | under 64 pixels: draws kverts | kpixels')
T=[0]*7
for k,a in sorted(g.items(),key=lambda t:-t[1][1])[:rows]:
    print(f'{" ".join(map(str,k)):28s}|{a[0]:6d}{a[1]/1e3:9.0f} |{a[2]:6d}{a[3]/1e3:9.0f} |{a[5]:6d}{a[6]/1e3:9.0f} |{a[4]/1e3:9.0f}')
for a in g.values(): T=[x+y for x,y in zip(T,a)]
print(f'{"all":28s}|{T[0]:6d}{T[1]/1e3:9.0f} |{T[2]:6d}{T[3]/1e3:9.0f} |{T[5]:6d}{T[6]/1e3:9.0f} |{T[4]/1e3:9.0f}')
big=sorted(draws,key=lambda x:-x['idx']*x['inst'])[:14]
for x in big: print(x['n'],x['idx'],x['inst'],'passed',x['s'],x['t'][:1],x['sh'][:2])
