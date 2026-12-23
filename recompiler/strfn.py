# strfn.py <word,word> <elf>: functions (by the F_ list) that refer to a text of the game containing a word
import re,sys,bisect,struct,glob
d=open(sys.argv[2],"rb").read(); words=sys.argv[1].split(",")
starts=sorted({int(x,16) for p in glob.glob("out-all2/Part*.cpp") for x in re.findall(r"^void F_([0-9a-f]+)\(",open(p).read(),re.M)}) if not glob.glob("starts.txt") else [int(x,16) for x in open("starts.txt")]
open("starts.txt","w").write("\n".join(map("{:x}".format,starts)))
hits={}
for w in words:
    for m in re.finditer(re.escape(w.encode()),d):
        a=d.rfind(b"\0",0,m.start())+1; e=d.find(b"\0",a); hits[a-0x4000]=d[a:e].decode("latin1")[:90]
end=0x26a2000+0x4000
for m in re.finditer(rb"[\x48\x4c]\x8d[\x05\x0d\x15\x1d\x25\x2d\x35\x3d]",d[0x4000:end]):
    at=m.start(); t=at+7+struct.unpack_from("<i",d,0x4000+at+3)[0]
    if t in hits: print("F_%x at %x: %s"%(starts[bisect.bisect_right(starts,at)-1],at,hits[t]))
