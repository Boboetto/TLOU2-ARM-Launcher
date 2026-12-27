"""tabscan.py [cache folder]: translated programs with a table (array) of images: kind of image, length, name"""
import sys,os,array,collections
C=sys.argv[1] if len(sys.argv)>1 else os.path.expanduser('~/.local/share/shadPS4/cache/CUSA10249-arm64')
here=os.path.dirname(os.path.abspath(__file__)); names={}
for l in open(here+'/shnames.txt'):
    w=l.split()
    if len(w)>=2: names[w[0].lower()]=w[1]
kind={0:'1D',1:'2D',2:'3D',3:'Cube',5:'Buffer'}
out=collections.defaultdict(set)
for f in sorted(os.listdir(C)):
    if not f.endswith('.spv'): continue
    W=array.array('I'); raw=open(C+'/'+f,'rb').read(); W.frombytes(raw[:len(raw)//4*4])
    i=5; im={}; const={}; arr={}; stage='?'
    while i<len(W):
        op=W[i]&0xffff; n=W[i]>>16
        if op==54 or n==0: break
        if op==15: stage={0:'vs',4:'ps',5:'cs',3:'gs',1:'hs',2:'ds'}.get(W[i+1],'?')
        elif op==25: im[W[i+1]]=(kind.get(W[i+3],W[i+3]),W[i+4],W[i+5],W[i+7])
        elif op==43 and n==4: const[W[i+2]]=W[i+3]
        elif op==28 and W[i+2] in im: arr[W[i+1]]=(im[W[i+2]],const.get(W[i+3]))
        i+=n
    for (k,depth,layers,sampled),n in arr.values(): out[(stage,k+('Array' if layers else ''),'read' if sampled==1 else 'written',n)].add(f.rsplit('_',1)[0])
for k,v in sorted(out.items(),key=lambda t:str(t[0])):
    print(k,len(v)); 
    for h in sorted(v)[:14]: print('    ',h,names.get(h.lower(),''))
