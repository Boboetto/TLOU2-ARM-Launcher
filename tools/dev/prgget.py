# prgget.py <merged list> <out dir> <hash>...: takes single programs out of a list and says which archives have them (<list>.from)
import sys,struct,os
f=open(sys.argv[1],'rb',1<<16); want={int(h,16) for h in sys.argv[3:]}; end=os.path.getsize(sys.argv[1]); o=0
while o<end and want:
    f.seek(o); h=f.read(12)
    if len(h)<12: break
    k,w=struct.unpack('<QI',h)
    if k in want:
        d=f.read(w*4+28); open(f'{sys.argv[2]}/{k:016x}.gcn','wb').write(d[-w*4:] if False else d[:w*4]); open(f'{sys.argv[2]}/{k:016x}.info','wb').write(d[w*4:]); want.discard(k)
    o+=12+w*4+28
print('missing',[hex(x) for x in want])
