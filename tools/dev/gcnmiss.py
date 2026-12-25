"""gcnmiss.py <gcnscan output>: operations the game uses and the translator of shadPS4 does not know"""
import sys,re,glob,os
R=os.path.expanduser('~/Progetti/TLOU2-ARM/work/shadPS4/src/shader_recompiler/frontend/')
src=open(R+'opcodes.h').read(); OPS={}
for m in re.finditer(r'enum class Opcode(\w+) : u32 \{(.*?)\};',src,re.S):
    t=OPS[m[1]]={}; n=0
    for name,val in re.findall(r'^\s*(\w+)\s*(?:=\s*(0x[0-9a-fA-F]+|\d+))?\s*,',re.sub(r'//.*','',m[2]),re.M):
        n=int(val,0) if val else n; t.setdefault(n,[]).append(name); n+=1
known=set(re.findall(r'Opcode::(\w+)',''.join(open(f).read() for f in glob.glob(R+'translate/*.cpp')+[R+'control_flow_graph.cpp',R+'fetch_shader.cpp'])))
rows=[l.split() for l in open(sys.argv[1])]; print(len(rows),'operations in use; categories',sorted(OPS))
for c,o,n,p,h in rows:
    names=OPS.get(c,{}).get(int(o),['?']) 
    if c=='EXP' or any(x in known for x in names): continue
    print(f'{c} {o} {"/".join(names)}: {n} times in {p} programs, first {h}')
