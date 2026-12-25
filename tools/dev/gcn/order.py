import re,sys
for f in sys.argv[1:]:
    base={}; out=[]
    for l in open(f):
        m=re.search(r's_load_dwordx(\d+) s\[(\d+):\d+\], s\[0:1\], (0x\w+)',l)
        if m:
            for i in range(int(m[1])): base[int(m[2])+i]=int(m[3],16)+i
        m=re.search(r'(image_store|image_load|buffer_store_dword) (v\S+), v\S+, s\[(\d+):',l)
        if m: out.append((m[1],hex(base.get(int(m[3]),-1))))
    print(f); [print('  ',*o) for o in out]
