# lea.py <from> <to> <elf>: functions that take the address of a variable in a range
import re,sys,bisect,struct,collections
d=open(sys.argv[3],"rb").read(); lo,hi=int(sys.argv[1],16),int(sys.argv[2],16); starts=[int(x,16) for x in open("starts.txt")]; c=collections.defaultdict(set)
for m in re.finditer(rb"[\x48\x4c]\x8d[\x05\x0d\x15\x1d\x25\x2d\x35\x3d]",d[0x4000:0x26a6000]):
    at=m.start(); t=at+7+struct.unpack_from("<i",d,0x4000+at+3)[0]
    if lo<=t<=hi: c[t].add("%x@%x"%(starts[bisect.bisect_right(starts,at)-1],at))
for t in sorted(c): print("%x"%t,len(c[t])," ".join(sorted(c[t])[:9]))
