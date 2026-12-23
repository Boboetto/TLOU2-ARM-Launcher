import sys,struct,re,os
def f11(v,m):
    e,f=v>>m,v&((1<<m)-1); return f*2.0**(-14-m) if e==0 else (65504. if e==31 else ((1<<m)+f)*2.0**(e-15-m))
def f16(h):
    s=-1 if h&0x8000 else 1; e=h>>10&31; m=h&1023; return s*(m*2.0**-24 if e==0 else (0 if e==31 else (1024+m)*2.0**(e-25)))
for p in sys.argv[2:]:
    n=os.path.basename(p); m=re.match(r'(\d+)_(\w+?)_([0-9a-f]+)_(\d+)x(\d+)_(\w+)_(\d+)\.raw',n); w,h,fmt=int(m[4]),int(m[5]),m[6]; b=open(p,'rb').read()
    if fmt.startswith('B10G11R11'): px=[(f11(v&2047,6),f11(v>>11&2047,6),f11(v>>22,5)) for v,in struct.iter_unpack('<I',b)]
    elif fmt=='R16G16B16A16Sfloat': px=[(f16(a),f16(c),f16(d)) for a,c,d,_ in struct.iter_unpack('<4H',b)]
    elif fmt.startswith('R8G8B8A8'): px=[(a/255,c/255,d/255) for a,c,d,_ in struct.iter_unpack('<4B',b)]
    elif fmt=='R16G16B16A16Uint': px=[(a/65535,c/65535,d/65535) for a,c,d,_ in struct.iter_unpack('<4H',b)]
    elif fmt.startswith('R8'): px=[(a/255,)*3 for a in b]
    else: print("?",fmt); continue
    g=float(sys.argv[1]); o=bytearray()
    for t in px[:w*h]:
        for x in t: o.append(int(255*min(1,max(0,x*g))**0.45))
    open("work/scratch/cmp3/"+n[:-4]+".ppm","wb").write(b"P6 %d %d 255\n"%(w,h)+bytes(o))
