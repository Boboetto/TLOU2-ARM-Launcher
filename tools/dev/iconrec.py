# iconrec.py <pid>: the game's own list of interface pictures (records of 0x38 bytes that point to names like html/x.png)
import sys,struct; sys.path.insert(0,"work/s")
from find import W,scan
g=W(int(sys.argv[1])); names=[b'html/x.png\0',b'html/missing.png\0',b'html/circle.png\0']
hits=scan(g,names); print([(hex(a),t) for a,t in hits])
ptr={struct.pack('<Q',a):t for a,t in hits if a%1==0}
refs=scan(g,list(ptr),60)
for a,p in refs:
    print('pointer at %x to %s'%(a,ptr[p]))
    try: d=g.read(a-0x38,0x38*3); [print('   ',' '.join('%016x'%x for x in struct.unpack_from('<7Q',d,0x38*i))) for i in range(3)]
    except Exception as e: print('   ',e)
