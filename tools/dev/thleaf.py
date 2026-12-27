# thleaf.py <x.scr> <thread words>...: leaf functions of these threads
import sys,re,collections
for want in sys.argv[2:]:
    leaf=collections.Counter(); n=0; h=None; first=None
    for l in open(sys.argv[1],errors='replace'):
        if l[0] not in '\n':
            if 'cpu-clock' in l and re.match(r'\s*\S.*\[\d+\]',l): h=l; first=True; continue
            if 'SWITCH' in l: h=None; continue
        if h and first and l.strip():
            if want in h[:20]:
                p=l.split(None,1); leaf[re.sub(r'\+0x[0-9a-f]+ \(.*','',p[1].strip())[:100]]+=1; n+=1
            first=False
    print('==',want,n); 
    for k,v in leaf.most_common(14): print('%5.1f %% %s'%(100*v/max(1,n),k))
