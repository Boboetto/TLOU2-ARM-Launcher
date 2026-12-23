import sys,re
from collections import defaultdict
fn=sys.argv[1]; frames=None
gap=defaultdict(lambda:[0,0]); dur=defaultdict(lambda:[0,0]); cs=defaultdict(lambda:[0,0,None,0]); rps=defaultdict(lambda:[0,0,0]); lrz=defaultdict(lambda:[0,0,0])
cur=('?',); dims=(0,0,0); ls=(0,0,0); stack=[]; prev=None; prevname=None; total=0; first=None
rp=None; rpt=0; sub=defaultdict(lambda:[0,0]); idle=0; lastend=None
smalls=[0]*6; smallt=[0]*6
for l in open(fn,errors='replace'):
    m=re.match(r'(\d{16})\s+([+-]\d+): (\w+) ?(.*)',l)
    if not m: continue
    t=int(m[1]); n=m[3]; a=m[4]
    if first is None: first=t
    if n=='start_cmd_buffer':
        if lastend is not None and t>lastend: idle+=t-lastend; gap['between submissions'][0]+=t-lastend; gap['between submissions'][1]+=1
        prev=t; prevname=n; continue
    if prev is None: prev=t; prevname=n; continue
    d=max(0,t-prev)
    if n.startswith('end_') and prevname=='start_'+n[4:]:
        dur[n[4:]][0]+=d; dur[n[4:]][1]+=1
    else:
        gap[f'{prevname} -> {n}'][0]+=d; gap[f'{prevname} -> {n}'][1]+=1
    if n.startswith('start_compute'):
        g=dict(re.findall(r'(\w+)=([^,]*)',a)); cur=(g.get('cs_sha1','?')[:10],); dims=tuple(int(g.get('num_groups_'+x,0)) for x in 'xyz'); ls=tuple(int(g.get('local_size_'+x,0)) for x in 'xyz')
    if n.startswith('end_compute'):
        c=cs[cur]; c[0]+=d; c[1]+=1; c[2]=ls; w=dims[0]*dims[1]*dims[2]; c[3]+=w
        b=0 if w<=1 else 1 if w<=8 else 2 if w<=64 else 3 if w<=512 else 4 if w<=4096 else 5
        smalls[b]+=1; smallt[b]+=d
    if n=='start_render_pass': rp=dict(re.findall(r'(\w+)=([^,]*)',a)); rpt=t
    if n=='end_render_pass' and rp:
        g=dict(re.findall(r'(\w+)=([^,]*)',a)); k=(rp['width']+'x'+rp['height'],rp['attachment_count'],rp['numberOfBins'],rp['loadCPP'],rp['storeCPP'],rp['clearCPP'],rp['hasDepth'],rp['ubwc'],'gmem' if g['tiledRender']=='true' else 'sys',g.get('forceRenderModeReason',''),g.get('lrz',''),g.get('lrzDisableReason','')+'@'+g.get('lrzDisabledAtDraw',''),g.get('lrzWriteDisableReason',''),rp.get('cbDisableReason',''))
        r=rps[k]; r[0]+=t-rpt; r[1]+=1; r[2]+=int(g['drawCount'])
    if n=='end_cmd_buffer': lastend=t
    prev=t; prevname=n
span=(t-first)
F=float(sys.argv[2])
print(f'span {span/1e6:.0f} ms, frames {F}, per frame {span/1e6/F:.1f}')
def show(d,title,k=20):
    print('==',title,'total %.1f ms/frame'%(sum(v[0] for v in d.values())/1e6/F))
    for a,v in sorted(d.items(),key=lambda x:-x[1][0])[:k]: print('%7.2f ms x%7.1f  %s'%(v[0]/1e6/F,v[1]/F,a))
show(dur,'durations'); show(gap,'gaps',28)
print('dispatches by groups (<=1,8,64,512,4096,more):',[(round(n/F,1),round(x/1e6/F,2)) for n,x in zip(smalls,smallt)])
print('== compute')
for a,v in sorted(cs.items(),key=lambda x:-x[1][0])[:40]: print('%6.2f ms x%6.1f %s local %s groups/call %.0f'%(v[0]/1e6/F,v[1]/F,a[0],v[2],v[3]/v[1]))
print('== render passes: size,att,bins,load,store,clear,depth,ubwc,mode,forced,lrz,why off,write off,cb')
for a,v in sorted(rps.items(),key=lambda x:-x[1][0])[:45]: print('%6.2f ms x%5.1f draws %6.1f %s'%(v[0]/1e6/F,v[1]/F,v[2]/F,' '.join(a)))
print('render passes total %.1f ms, x%.0f'%(sum(v[0] for v in rps.values())/1e6/F,sum(v[1] for v in rps.values())/F))
