import re,sys
lo=int(sys.argv[2],16); hi=lo+int(sys.argv[3],16)
for l in open(sys.argv[1],errors="replace"):
    m=re.match(r'(?:F )?pass (\d+) (.*)',l)
    if not m: continue
    for t,a,s in re.findall(r'\b([RW])(?:raw|fmt):0x([0-9a-f]+)\+0x([0-9a-f]+)',l):
        a=int(a,16); s=int(s,16)
        if s<0x40000000 and a<hi and a+s>lo: print("buf",t,l[:200].rstrip()); break
    for w,a in re.findall(r'\bI(W?):([0-9a-f]{8,})',l):
        a=int(a,16)
        if lo<=a<hi: print("img",w or "r",hex(a),l[:120].rstrip())
