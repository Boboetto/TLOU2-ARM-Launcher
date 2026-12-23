# dec.py <spirv-dis text>: SPIR-V as nested pseudo code; what is used once is written where it is used
import sys,re
from collections import defaultdict
L=[l.strip() for l in open(sys.argv[1]) if l.strip() and not l.startswith(';')]
names={};const={};ops={};uses=defaultdict(int);body=[];types={};infn=False
def toks(s): return re.findall(r'"[^"]*"|\S+',s)
for l in L:
    m=re.match(r'(%\S+) = (.*)',l); r=None; t=toks(m[2] if m else l)
    if m: r=m[1]
    o=t[0]
    if o=='OpName': names[t[1]]=t[2].strip('"')
    if o.startswith('OpConstant'):
        v=t[2] if len(t)>2 else o[10:]
        if o=='OpConstantComposite': v='{'+','.join(const.get(x,x) for x in t[2:])+'}'
        elif re.fullmatch(r'\d+',v) and int(v)>65535: v=hex(int(v))
        const[r]=v
    if o=='OpFunction': infn=True
    if infn:
        body.append((r,o,t[1:]))
        for x in t[1:]:
            if x.startswith('%'): uses[x]+=1
    if r: ops[r]=(o,t[1:])
defs={r:(o,a) for r,o,a in body if r}
B={'OpIAdd':'+','OpISub':'-','OpIMul':'*','OpFAdd':'+','OpFSub':'-','OpFMul':'*','OpFDiv':'/','OpUDiv':'/u','OpBitwiseAnd':'&','OpBitwiseOr':'|','OpBitwiseXor':'^','OpShiftLeftLogical':'<<','OpShiftRightLogical':'>>','OpShiftRightArithmetic':'>>s','OpLogicalAnd':'&&','OpLogicalOr':'||','OpINotEqual':'!=','OpIEqual':'==','OpULessThan':'<u','OpSLessThan':'<','OpULessThanEqual':'<=u','OpSLessThanEqual':'<=','OpUGreaterThan':'>u','OpUGreaterThanEqual':'>=u','OpSGreaterThan':'>','OpSGreaterThanEqual':'>=','OpFOrdLessThan':'<f','OpFOrdLessThanEqual':'<=f','OpFOrdGreaterThan':'>f','OpFOrdGreaterThanEqual':'>=f','OpFOrdEqual':'==f','OpFOrdNotEqual':'!=f','OpFUnordNotEqual':'!=f','OpFUnordLessThan':'<f','OpFUnordGreaterThan':'>f','OpFUnordLessThanEqual':'<=f','OpFUnordGreaterThanEqual':'>=f','OpFUnordEqual':'==f','OpLogicalNotEqual':'^^','OpLogicalEqual':'=='}
nodup={'OpLoad','OpImageSampleExplicitLod','OpImageFetch','OpImageRead','OpImageGather','OpPhi','OpFunctionCall','OpImageSampleImplicitLod','OpImageSampleDrefExplicitLod','OpAtomicIAdd'}
def nm(x):
    if x in const: return const[x]
    return names.get(x,x[1:] if x.startswith('%') else x)
def ex(x,d=0,top=False):
    if x in const: return const[x]
    if x not in defs or (not top and (uses[x]>1 or defs[x][0]=='OpPhi' or d>14)) and not (x in defs and defs[x][0] in('OpAccessChain','OpBitcast','OpInBoundsAccessChain')): return ('v'+x[1:]) if x in defs else nm(x)
    o,a=defs[x]; e=lambda y:ex(y,d+1)
    if o in B: return f'({e(a[1])} {B[o]} {e(a[2])})'
    if o in('OpBitcast','OpCopyObject'): return e(a[1])
    if o=='OpSelect': return f'({e(a[1])} ? {e(a[2])} : {e(a[3])})'
    if o in('OpAccessChain','OpInBoundsAccessChain'): return nm(a[1])+''.join('['+e(y)+']' for y in a[2:])
    if o=='OpLoad': return '*'+e(a[1])
    if o=='OpExtInst': return f'{a[2]}({", ".join(e(y) for y in a[3:])})'
    if o=='OpCompositeExtract': return e(a[1])+'.'+'xyzw'[int(a[2])] if len(a)==3 and int(a[2])<4 else e(a[1])+'.'+'.'.join(a[2:])
    return f'{o[2:]}({", ".join(e(y) if y.startswith("%") else y for y in a[1:])})'
lab={};cur=None;phi=defaultdict(list)
for r,o,a in body:
    if o=='OpLabel': cur=r
    if o=='OpPhi':
        for i in range(1,len(a),2): phi[a[i+1]].append((r,a[i]))
ind=0;ends=[]
for r,o,a in body:
    if o=='OpLabel':
        while r in ends: ends.pop(); ind-=1; print('  '*ind+'}')
        print('  '*ind+f'L{r[1:]}:'); cur=r; continue
    if o in('OpSelectionMerge','OpLoopMerge'):
        for p,v in phi.get(cur,[]): print('  '*ind+f'v{p[1:]} <- {ex(v)}')
        print('  '*ind+('if {' if o=='OpSelectionMerge' else 'loop {')+f' // until L{a[0][1:]}'); ends.append(a[0]); ind+=1; merged=cur; continue
    if o=='OpBranchConditional': 
        if not(ends and merged==cur if 'merged' in globals() else False):
            for p,v in phi.get(cur,[]): print('  '*ind+f'v{p[1:]} <- {ex(v)}')
        print('  '*ind+f'? {ex(a[0])} -> L{a[1][1:]} : L{a[2][1:]}'); continue
    if o=='OpBranch':
        if globals().get('merged')!=cur:
            for p,v in phi.get(cur,[]): print('  '*ind+f'v{p[1:]} <- {ex(v)}')
        print('  '*ind+f'goto L{a[0][1:]}'); continue
    if o=='OpPhi': continue
    if o=='OpStore': print('  '*ind+f'{ex(a[0])} = {ex(a[1])}'); continue
    if r and (uses[r]>1 or o in nodup and uses[r]!=1) and o not in('OpAccessChain','OpInBoundsAccessChain','OpBitcast'): print('  '*ind+f'v{r[1:]} = {ex(r,0,True)}'); continue
    if not r and o not in('OpFunctionEnd','OpUnreachable'): print('  '*ind+o[2:]+' '+', '.join(ex(y) if y.startswith('%') else y for y in a))
