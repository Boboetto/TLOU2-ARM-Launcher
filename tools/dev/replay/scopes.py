import re,sys,os,glob,collections,multiprocessing as mp
G='/var/home/armada/Progetti/TLOU2-ARM/work/s/gcn/'; sys.path.insert(0,G); a=sys.argv; sys.argv=['x']; import gdis; sys.argv=a
R=re.compile(r's\[(\d+):(\d+)\]|\bs(\d+)\b|\b(vcc_lo|vcc_hi|vcc|m0|exec_lo|exec_hi|exec|scc|vccz|execz)\b')
SP={'vcc_lo':[106],'vcc_hi':[107],'vcc':[106,107],'m0':[124],'exec_lo':[126],'exec_hi':[126],'exec':[126],'scc':[128],'vccz':[106,107],'execz':[126]}
def regs(t):
    o=set()
    for m in R.finditer(t):
        o|=set(range(int(m[1]),int(m[2])+1)) if m[1] else {int(m[3])} if m[3] else set(SP[m[4]])
    return o
NOSCCW=re.compile(r's_(mov|cselect|bfm|mul_i32|brev|ff[01]|flbit|sext|movrel|getpc|setpc|swappc|cmov|movk|cmovk|mulk|load|buffer|waitcnt|nop|branch|cbranch|endpgm|sendmsg|barrier|dcache)')
def split(r):
    o=[];d=0;c=''
    for ch in r:
        d+=(ch=='[')-(ch==']')
        if ch==',' and d==0: o.append(c.strip()); c=''
        else: c+=ch
    if c.strip(): o.append(c.strip())
    return o
def rw(op,rest):
    ops=split(rest); r,w=set(),set(); nd=1
    if re.match(r's_(cmp|bitcmp|branch|cbranch|waitcnt|nop|endpgm|sendmsg|barrier|setpc|cmpk|setreg|dcache)|exp|ds_(?!read|.*_rtn|consume|append|ordered|swizzle)|buffer_store|image_store|tbuffer_store',op): nd=0
    if op.startswith(('v_add_i32','v_sub_i32','v_subrev_i32','v_addc','v_subb','v_mad_u64','v_mad_i64','v_div_scale')): nd=2
    for i,x in enumerate(ops): (w if i<nd else r).update(regs(x))
    if op.startswith('s_'):
        if not NOSCCW.match(op): w.add(128)
        if re.match(r's_(cselect|addc|subb|cmov|cbranch_scc)',op): r.add(128)
        if op.startswith('s_cbranch_vcc'): r|={106,107}
        if op.startswith('s_cbranch_exec') or 'saveexec' in op: r.add(126)
        if 'saveexec' in op: w.add(126)
        if op.startswith(('s_movk_i32',)): pass
        elif op.startswith(('s_addk','s_mulk','s_cmovk')): r|=w-{128}
    if op.startswith(('ds_','v_movrel','v_interp','s_movrel','s_sendmsg')): r.add(124)
    if op.startswith('v_cmpx'): w.add(126)
    if op.startswith('v_div_fmas'): r|={106,107}
    if re.match(r'v_(mac|madmk|madak)',op): pass
    return r,w
def ign(op,rest): return op.startswith('s_') or op.startswith(('v_readlane','v_writelane','v_readfirstlane','ds_ordered')) or op.startswith('exp') and ' vm' in rest
def open_(op,rest): return op=='s_and_saveexec_b64' or op=='s_andn2_b64' and rest.startswith('exec') or op.startswith('v_cmpx')
def close_(op,rest): return op=='s_mov_b64' and rest.startswith('exec') or op in('s_cbranch_execz','s_endpgm') or op=='s_andn2_b64' and rest.startswith('exec')
def study(f):
    try: data=open(f,'rb').read(); T=gdis.disassemble(data)
    except Exception as e: return f,None,str(e)
    I=[]; pc={}
    for l in T:
        m=re.match(r'\t(\S+)\s*(.*?) // encoding: .* @([0-9a-f]+)$',l)
        if not m: return f,None,l
        pc[int(m[3],16)]=len(I); I.append((m[1],m[2],int(m[3],16)))
    n=len(I); RW=[rw(a,b) for a,b,_ in I]; lab={0}; suc=[]
    for i,(op,rest,at) in enumerate(I):
        s=[]
        if op.startswith(('s_branch','s_cbranch')):
            k=int(rest.split()[0]); k=k-65536 if k>32767 else k; t=pc.get(at+4+4*k)
            if t is None: return f,None,'jump'
            lab|={t,i+1}; s.append(t)
        if op!='s_branch' and op!='s_endpgm' and i+1<n: s.append(i+1)
        if op=='s_endpgm': lab.add(i+1)
        suc.append(s)
    live=[set() for _ in range(n+1)]; ch=True
    while ch:
        ch=False
        for i in range(n-1,-1,-1):
            o=set().union(*(live[s] for s in suc[i])) if suc[i] else set()
            x=(o-RW[i][1])|RW[i][0]
            if x!=live[i]: live[i]=x; ch=True
    L=sorted(x for x in lab if x<=n); found=[]
    if L[-1]!=n: L.append(n)
    for b,e in zip(L,L[1:]):
        cur=-1
        for i in range(b,e):
            op,rest,_=I[i]; cl=close_(op,rest)
            if (cl or i==e-1) and cur!=-1:
                if i-cur==1 and cl: cur=i if open_(op,rest) else -1; continue
                last=i if not cl else i-1
                x=[k for k in range(cur+1,last+1) if not ign(I[k][0],I[k][1])]
                if x:
                    a,z=x[0],x[-1]
                    for k in range(a,z+1):
                        if ign(I[k][0],I[k][1]) and not I[k][0].startswith(('s_waitcnt','s_nop')):
                            W=RW[k][1]-{126}; end=live[z+1] if z+1<n else set(); bad=W&end
                            # overwritten later inside the scope by another one: still inside
                            if bad:
                                er=set().union(*(RW[j][0] for j in range(a,k))); ew=set().union(*(RW[j][1] for j in range(a,k)))
                                hoist=not(RW[k][0]&ew) and not(RW[k][1]&(er|ew)); found.append((I[k][0],'hoist' if hoist else 'stuck','scc' if bad=={128} else 'm0' if bad=={124} else 'reg',I[k][2]))
                cur=-1
            if open_(op,rest): cur=i
    return f,found,None
if __name__=='__main__':
    F=sorted(glob.glob(sys.argv[1])); C=collections.Counter(); H=collections.defaultdict(list); bad=0
    with mp.Pool(4) as p:
        for f,x,e in p.imap_unordered(study,F,chunksize=16):
            if x is None: bad+=1; C['error '+e[:20]]+=1; continue
            h=f.split('/')[-1].split('.')[0]
            for y in x: H[h].append(y)
    print(len(F),'programs, not read',bad,'| with the defect',len(H)); print(collections.Counter(y[1:3] for v in H.values() for y in set((a,b,c) for a,b,c,_ in v)))
    print({k:v for k,v in C.items()})
    import json; json.dump(H,open('/var/tmp/scopes.json','w'))
    for h,v in list(sorted(H.items(),key=lambda t:len(t[1])))[:14]: print(h,len(v),v[:3])
    print('rope' , H.get('0x05e2578291cc5aae'))
