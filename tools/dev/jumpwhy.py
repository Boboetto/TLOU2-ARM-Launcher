"""jumpwhy.py <name> [first frame]: do the windows of 50 frames with strong single-frame jumps of light (dark, 15+ blocks) hold more shader compilations, [overlap], [owner]... than the others?"""
import sys,re,subprocess,collections
n=sys.argv[1]; first=int(sys.argv[2]) if len(sys.argv)>2 else 0; S='work/'
d=subprocess.run([S+'s/dark',S+'light/%s.rgb'%n,'x'],capture_output=True,text=True).stdout.splitlines()[-1]
J=collections.Counter(int(a)//50 for a,b in (x.split(':') for x in d.split() if ':' in x) if 15<=int(b)<1000 and int(a)>=first)
W=collections.defaultdict(set); w=0
K={'compile':r'CompileModule: Compiling','pipeline':r'GetGraphicsPipeline: Compiling|GetComputePipeline: Compiling','overlap':r'\[overlap\]','owner':r'\[owner\]','moved':r'\[moved\]','reused':r'\[reused\]|IsReused','realslots':r'NoteRealSlots','waited':r'\[pipelines\].*waited [1-9]','gpuorder':r'\[order\]','meta':r'\[meta\]','shot':r'SavePendingScreenshot'}
for l in open('/var/tmp/%s.txt'%n,errors='replace'):
    m=re.search(r'\[light\] until frame (\d+)',l)
    if m: w=int(m[1])//50; continue
    for k,p in K.items():
        if re.search(p,l): W[k].add(w)
allw=[x for x in range(first//50,w)]; good=[x for x in allw if x not in J]
print(n,'windows',len(allw),'with jumps',len(J))
for k in K: print('  %-10s in %3.0f %% of windows with jumps, %3.0f %% of the others'%(k,100*sum(x in W[k] for x in J)/max(1,len(J)),100*sum(x in W[k] for x in good)/max(1,len(good))))
