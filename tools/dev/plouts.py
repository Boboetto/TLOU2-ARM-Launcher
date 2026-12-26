import glob,struct,re,sys
from PIL import Image
N=dict(l.strip().split(' ',1) for l in open('work/s/shnames.txt'))
def f11(v,mb):
    e=v>>mb; m=v&((1<<mb)-1)
    return 0 if e==31 else (m/(1<<mb)+1)*2.0**(e-15) if e else m/(1<<mb)*2.0**-14
T6=[f11(i,6) for i in range(2048)]; T5=[f11(i,5) for i in range(1024)]
d=sys.argv[1]; fr=sys.argv[2:4+0]; out=sys.argv[4]
rows=[]; 
for n in map(int,sys.argv[2:4]):
    L=open(f'{d}/{n:06}.txt').read()
    ps=glob.glob(f'{d}/{n:06}.*960x540x1.*')
    r={}
    for p in ps:
        m=re.search(r'\.([0-9a-f]+)_([TWs])_([0-9a-f]+)_960x540x1\.(\d+)$',p)
        r.setdefault((m[1],m[2],m[4]),[]).append(p)
    rows.append((n,r))
keys=sorted(set(rows[0][1])|set(rows[1][1]))
tiles=[]
for k in keys:
    a=rows[0][1].get(k,[]); b=rows[1][1].get(k,[])
    a.sort(); b.sort()
    for i in range(max(len(a),len(b))):
        t=[]; ms=[]
        for q in (a,b):
            if i>=len(q): t.append(None); ms.append(None); continue
            x=open(q[i],'rb').read(); im=Image.new('RGB',(240,135)); px=im.load(); s=0
            for y in range(135):
                for c in range(240):
                    o=(y*4*960+c*4)
                    if k[2]=='122':
                        w=struct.unpack_from('<I',x,o*4)[0]; v=(T6[w&2047],T6[w>>11&2047],T5[w>>22]); s+=sum(v); px[c,y]=tuple(min(255,int(255*(z*2.5)**0.45)) for z in v)
                    elif k[2] in('95','97'):
                        st=4 if k[2]=='95' else 8; v=struct.unpack_from('<2H',x,o*st)[0]/65535; s+=v; px[c,y]=(int(v*255),)*3
                    elif k[2] in ('127','13'): v=x[o]; s+=v; px[c,y]=(v*37&255,v*11&255,v*5&255)
                    else: v=x[o*(len(x)//518400)]; s+=v; px[c,y]=(v,)*3
            t.append(im); ms.append(round(s/(240*135),4))
        nm=N.get('0x'+k[0].zfill(16),k[0])[:34]; print(nm,k[1],k[2],[q[i].split('_')[-2] if i<len(q) else '-' for q in (a,b)],ms)
        tiles.append((nm,t))
S=Image.new('RGB',(4*245,140*((len(tiles)+1)//2)))
for i,(nm,t) in enumerate(tiles):
    for j,im in enumerate(t):
        if im: S.paste(im,((i%2)*490+j*245,i//2*140))
S.save(out)
