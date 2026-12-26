# Every pass and event of a frame that touches guest memory [address, +size): plbuf.py <file.txt> <hex address (b...)> <hex size>
import re,sys
f,a,z=sys.argv[1],int(sys.argv[2],16),int(sys.argv[3],16)
N=dict(l.strip().split(' ',1) for l in open('work/s/shnames.txt'))
st=[]
for i,l in enumerate(open(f),1):
    if l.startswith('stage'): st.append(l.split()[1]); continue
    run=l.startswith(('draw','dispatch')); hit=[]
    for m in re.finditer(r'\bb([0-9a-f]+)\+([0-9a-f]+)(w?)',l):
        b,s=int(m[1],16),int(m[2],16)
        if b<a+z and b+s>a and s<0x4000000: hit.append(m[0])
    if not run:
        for m in re.finditer(r'\b1?[36]?0?([0-9a-f]{7,8})\b',l.split(' x')[0]):
            b=int(m[1],16)
            if a<=b<a+z: hit.append('')
    for m in re.finditer(r'\b1[36]0([0-9a-f]{7}):(\d+)x(\d+)',l):
        b=int(m[1],16)
        if b<a+z and b+int(m[2])*int(m[3])>a: hit.append(m[0])
    if hit: print(i,','.join(N.get(s,s) for s in st)[:50] if run else l.strip()[:120],' '.join(h for h in hit if h)[:160])
    if run: st=[]
