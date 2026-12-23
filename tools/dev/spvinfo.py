import sys,struct,glob,os
# per module: stage, local size, side effects of fragment shaders
sto_types={}
for f in sorted(glob.glob(sys.argv[1]+'/*.spv')):
    b=open(f,'rb').read(); w=struct.unpack('<%dI'%(len(b)//4),b[:len(b)//4*4])
    if w[0]!=0x07230203: continue
    i=5; model=None; ls=None; modes=[]; types={}; var={}; cnt={}; stores=set(); names={}; psb=0; chain={}; nstore={}
    while i<len(w):
        op=w[i]&0xffff; n=w[i]>>16
        if n==0: break
        a=w[i+1:i+n]
        if op==15: model=a[0]
        elif op==16:
            if a[1]==17: ls=a[2:5]
            else: modes.append(a[1])
        elif op==5: names[a[0]]=b''.join(struct.pack('<I',x) for x in a[1:]).split(b'\0')[0].decode('latin1')
        elif op==32: types[a[0]]=a[1]
        elif op==59: var[a[1]]=(a[0],a[2])
        elif op in(65,66): chain[a[1]]=a[2]
        elif op in(62,): 
            p=a[0]
            r=chain.get(p,p)
            while r in chain: r=chain[r]
            if r in var:
                sc=var[r][1]
                if sc not in(6,7,3,4): nstore[names.get(r,'?')+f':sc{sc}']=nstore.get(names.get(r,'?')+f':sc{sc}',0)+1
            else: nstore['ptr']=nstore.get('ptr',0)+1
        elif op==99: nstore['imagewrite']=nstore.get('imagewrite',0)+1
        elif 227<=op<=242: nstore['atomic']=nstore.get('atomic',0)+1
        elif op in(252,4416,5380): nstore['kill']=nstore.get('kill',0)+1
        elif op==246: cnt['loops']=cnt.get('loops',0)+1
        i+=n
    print(os.path.basename(f),{4:'fs',5:'cs',0:'vs'}.get(model,model),ls or '',modes,dict(cnt),nstore,len(b)//4)
