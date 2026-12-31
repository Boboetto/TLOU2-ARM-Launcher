# dbg.py <out> <label>:<id,id,...> ...: notes values of the point 6 at the start of blocks (after the phis), in words behind the buffer 1
import os,re,sys
T=os.environ.get('WORK','/var/tmp/replay')+'/'
L=open(T+(__import__('os').environ.get('BASE','rope')+'.spvasm')).read().split('\n'); types={}
for l in L:
    m=re.match(r'\s*(%\S+) = \S+ (%\S+)',l)
    if m: types[m[1]]=m[2]
n=[100000]; k=0
def new(): n[0]+=1; return f'%{n[0]}'
consts=[]
def c(v): return f'%u32_dbg_{v}'
need=set()
PT=__import__('os').environ.get('PT','6')
for a in sys.argv[2:]:
    lab,ids=a.split(':'); at=next(i for i,l in enumerate(L) if re.match(rf'\s*%{lab} = OpLabel',l))+1
    while 'OpPhi' in L[at]: at+=1
    out=[]; x=new(); need.add(int(PT)); out.append(f'{x} = OpIEqual %bool_id {"%"+__import__("os").environ.get("IDX","1364")} {c(int(PT))}')
    for i in ids.split(','):
        v='%'+i; t=types[v]; u=v
        if t=='%f32_id': u=new(); out.append(f'{u} = OpBitcast %u32_id {v}')
        if t=='%bool_id': u=new(); out.append(f'{u} = OpSelect %u32_id {v} %u32_id_1 %u32_id_0')
        need|={1310+k,1310+1000}; s=new(); p=new(); out+= [f'{s} = OpSelect %u32_id {x} {c(1310+k)} {c(2310)}',f'{p} = OpAccessChain %_ptr_StorageBuffer_u32_id %ssbo_1 %u32_id_0 {s}',f'OpStore {p} {u}']; print(k,lab,i,end='; '); k+=1
    L[at:at]=out
i=next(i for i,l in enumerate(L) if '%u32_id_1 = OpConstant' in l)
L[i:i]=[f'{c(v)} = OpConstant %u32_id {v}' for v in sorted(need)]
open(T+'v/'+sys.argv[1]+'.spvasm','w').write('\n'.join(L)); print()
