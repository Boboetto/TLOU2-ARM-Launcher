"""tline.py <log without colours> [window, -1 = last] [frames]: reads the [tl] lines (SHADPS4_TIMELINE=1) and shows per drawn frame: when the GPU had nothing to do and who was late"""
import sys,re,collections
L=open(sys.argv[1],errors='replace').read().split('\n'); W=int(sys.argv[2]) if len(sys.argv)>2 else -1
wins=[]; names={}; last=1e9
for l in L:
    m=re.search(r'\[tln\] (\d+) (.*)',l)
    if m: names[m[1]]=m[2].strip(); continue
    m=re.search(r'\[tl\] ([\d.]+) (\d+) (.*) (0x[0-9a-f]+)$',l)
    if m:
        t=float(m[1])
        if t<last-300: wins.append([])
        last=t; wins[-1].append((t,m[2],m[3],int(m[4],16)))
print(len(wins),'windows',[len(w) for w in wins]); w=sorted(wins[W])
sub={v:t for t,_,e,v in w if e=='in the queue'}; done={v:t for t,_,e,v in w if e=='gpu finished'}; rec={v:t for t,_,e,v in w if e=='vk submit'}
gaps=[]; ticks=sorted(k for k in done if k-1 in done and k in sub)
busy=0
for k in ticks:
    if done[k]-done[k-1]>=0:
        g=sub[k]-done[k-1]
        if g>0.05: gaps.append((done[k-1],sub[k],k))
span=done[ticks[-1]]-done[ticks[0]]
print('span %.0f ms, GPU without work %.1f ms in %d gaps, of them over 1 ms: %d'%(span,sum(b-a for a,b,_ in gaps),len(gaps),sum(b-a>1 for a,b,_ in gaps)))
flips=[t for t,_,e,_ in w if e=='drawn flip']; print('drawn flips',[round(x,1) for x in flips]); print('decoded flips',[round(t,1) for t,_,e,_ in w if e=='decoded flip'])
waits=[]; op=None
for t,_,e,v in w:
    if e=='label wait': op=(t,v)
    elif e=='label there' and op: waits.append((op[0],t,op[1])); op=None
print('decoder at labels: %.1f ms in %d waits'%(sum(b-a for a,b,_ in waits),len(waits)))
for a,b,v in sorted(waits,key=lambda x:x[0]-x[1])[:12]: print('   %7.1f-%7.1f (%.1f) label %x'%(a,b,b-a,v))
print('gaps over 0.5 ms:')
for a,b,k in gaps:
    if b-a<0.5: continue
    held=[ '%x since %.1f'%(v,x) for x,y,v in waits if x<b and y>a]
    ev=[(t,names.get(th,th)[:14],e,v) for t,th,e,v in w if a-2<=t<=b and e not in('in the queue','gpu finished')]
    print(' %7.1f-%7.1f (%.1f) before submit %d, recorded at %.1f; decoder held by %s'%(a,b,b-a,k,rec.get(k,-1),held)); 
    c=collections.Counter('%s: %s'%(n,e) for _,n,e,_ in ev); print('      ',dict(c.most_common(8)))
