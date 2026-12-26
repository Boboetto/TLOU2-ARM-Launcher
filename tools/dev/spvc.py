#!/usr/bin/env python3
"""spvc.py <disasm.txt> <from> <to>: SPIR-V text as short pseudo code; single-use pure values are folded into their user."""
import re,sys
L=open(sys.argv[1]).read().split('\n'); a,b=int(sys.argv[2]),int(sys.argv[3]); d={}; use={}
OP={'OpFMul':'*','OpFAdd':'+','OpFSub':'-','OpFDiv':'/','OpIAdd':'+','OpISub':'-','OpIMul':'*','OpBitwiseAnd':'&','OpBitwiseOr':'|','OpLogicalAnd':'&&','OpLogicalOr':'||','OpShiftLeftLogical':'<<','OpShiftRightLogical':'>>','OpFOrdLessThan':'<','OpFOrdGreaterThan':'>','OpFOrdGreaterThanEqual':'>=','OpFOrdLessThanEqual':'<=','OpFOrdEqual':'==','OpFOrdNotEqual':'!=','OpFUnordNotEqual':'!=','OpIEqual':'==','OpINotEqual':'!=','OpSLessThan':'<s','OpULessThan':'<u','OpULessThanEqual':'<=u','OpUGreaterThan':'>u','OpUGreaterThanEqual':'>=u','OpUDiv':'/u','OpBitwiseXor':'^'}
for i,l in enumerate(L):
    m=re.match(r'\s*(%\S+) = (Op\S+)\s*(.*)',l)
    if m: d[m[1]]=(m[2],m[3].split(),i)
    for x in re.findall(r'%\S+',l.split(' = ')[-1]): use[x]=use.get(x,0)+1
def c(x): return re.sub(r'^%(f32|u32|s32)_id_','',x).replace('_','.') if re.match(r'^%(f32|u32|s32)_id_',x) else x
def e(x,dep=0):
    if x not in d or dep>9: return c(x)
    o,w,i=d[x]
    if o in('OpConstant','OpVariable','OpLabel','OpPhi','OpTypePointer') : return c(x)
    if dep and use.get(x,0)>1 and o not in('OpBitcast','OpAccessChain','OpFNegate','OpLogicalNot') : return x
    return f(x,dep)
def f(x,dep=0):
    o,w,i=d[x]; g=lambda y:e(y,dep+1)
    if o in OP: return f'({g(w[1])} {OP[o]} {g(w[2])})'
    if o=='OpBitcast': return g(w[1])
    if o=='OpFNegate': return '-'+g(w[1])
    if o=='OpLogicalNot': return '!'+g(w[1])
    if o=='OpSelect': return f'({g(w[1])} ? {g(w[2])} : {g(w[3])})'
    if o=='OpAccessChain': return w[1]+'['+','.join(g(y) for y in w[2:] if y!='%u32_id_0')+']'
    if o=='OpLoad': return g(w[1])
    if o=='OpExtInst': return w[2]+'('+','.join(g(y) for y in w[3:])+')'
    if o=='OpCompositeExtract': return g(w[1])+'.'+'xyzw'[int(w[2])]
    if o=='OpCompositeConstruct': return 'v('+','.join(g(y) for y in w[1:])+')'
    if o=='OpPhi': return 'phi('+' '.join(c(y) for y in w[1:])+')'
    return o[2:]+'('+','.join(g(y) for y in w[1:])+')'
for i in range(a-1,b):
    l=L[i]; m=re.match(r'\s*(%\S+) = (Op\S+)',l)
    if m:
        if m[2]=='OpLabel': print(m[1]+':'); continue
        if m[2] in('OpConstant','OpBitcast','OpAccessChain') or (use.get(m[1],0)<=1 and m[2]!='OpPhi'): continue
        print('  ',m[1],'=',f(m[1]))
    else:
        w=l.split()
        if w and w[0]=='OpBranchConditional': print('   if',e(w[1]),'->',w[2],'else',w[3])
        elif w and w[0]=='OpStore': print('  ',e(w[1]),':=',e(w[2]))
        elif w: print('  ',' '.join(w))
