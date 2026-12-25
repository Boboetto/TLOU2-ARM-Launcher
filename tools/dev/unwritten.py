"""unwritten.py <file of [frame] lines>: large images that a pass reads although nothing in the frame wrote them before, and who reads them"""
import re,sys
P=[];cur=None
for l in open(sys.argv[1],errors='replace'):
    l=l.rstrip('\n')
    if re.match(r'pass \d+',l): cur=[l,[]]; P.append(cur)
    elif cur: cur[1].append(l)
wr={}; seen=set()
for i,(h,xs) in enumerate(P):
    now=[]
    for x in xs:
        m=re.match(r'\s+(sampled|storage|colour|depth|target\w*)\D*?(0x[0-9a-f]+) (\d+)x(\d+)x(\d+) layers (\d+) mips (\d+) (\S+) tile (\d+) flags (0x[0-9a-f]+)',x)
        if m:
            if m[1]=='sampled':
                if m[2] not in wr and int(m[3])*int(m[4])>=60000 and 'Block' not in m[8] and (m[2],m[8]) not in seen: seen.add((m[2],m[8])); print(i,h[:70],'|',x.strip()[:130])
            else: now.append(m[2])
        m=re.match(r'\s+(colour \d+|depth) (0x[0-9a-f]+)',x)
        if m: now.append(m[2])
    for a in now: wr.setdefault(a,i)
    for a in re.findall(r'W\w*:(0x[0-9a-f]+)\+',h)+['0x'+b for b in re.findall(r'IW:([0-9a-f]+)',h)]: wr.setdefault(a,i)
print(len(P),'passes')
