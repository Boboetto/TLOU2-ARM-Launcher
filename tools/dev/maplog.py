# maplog.py <file of maplog.so> [hh:mm:ss from]: for every read fault of the GPU since then: what lay at that address, when it went, what came before and after
import sys,struct,subprocess,re,time,datetime,bisect
d=open(sys.argv[1],'rb').read(); R=struct.Struct('<QIIQQII'); N={}; ev=[]
for t,op,h,a,l,f,tid in R.iter_unpack(d[:len(d)//40*40]):
    if op==9: N[h]=struct.pack('<QQ',a,l).split(b'\0')[0].decode('latin1')
    else: ev.append((t,op,h,a,l,f,tid,N.get(h,'')))
print(len(ev),'mappings',sum(e[1]==0 for e in ev),'of them undone; from',time.strftime('%H:%M:%S',time.localtime(ev[0][0]/1e9)),'to',time.strftime('%H:%M:%S',time.localtime(ev[-1][0]/1e9)))
j=subprocess.run(['journalctl','-k','-b','--no-pager','-o','short-unix'],capture_output=True,text=True).stdout
F=[(float(l.split()[0]),int(re.search(r'iova=([0-9a-f]+)',l)[1],16)) for l in j.split('\n') if 'gpu fault' in l]
for t,a in F:
    if not ev[0][0]/1e9-1<t<ev[-1][0]/1e9+3: continue
    h=[e for e in ev if e[3]<=a<e[3]+e[4]]
    print('%s fault at %#x'%(time.strftime('%H:%M:%S',time.localtime(t))+('%.3f'%(t%1))[1:],a))
    b=[e for e in h if e[0]/1e9<=t]; z=[e for e in h if e[0]/1e9>t]
    for e in b[-4:]+z[:1]:
        print('   %+10.1f ms %s handle %d "%s" %#x + %#x (offset %#x) queue %d'%((e[0]/1e9-t)*1e3,['undone','mapped','nothing mapped'][e[1]],e[2],e[7],e[3],e[4],a-e[3],e[5]))
    if not h:
        near=[e for e in ev if e[1]==1 and e[0]/1e9<=t]; lo=max((e for e in near if e[3]<=a),key=lambda e:e[3],default=None)
        print('   never mapped; below it: '+(f'{lo[3]:#x} + {lo[4]:#x} "{lo[7]}", {a-lo[3]-lo[4]:#x} behind its end' if lo else 'nothing'))
