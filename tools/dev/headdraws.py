"""headdraws.py <frame record> <dump dir> <x0,y0,x1,y1> [from to]: which draws of the depth pass changed the depth inside a box of the 640x360 pictures"""
import re,sys,os,struct
rec,D=sys.argv[1:3]; x0,y0,x1,y1=[int(v) for v in sys.argv[3].split(',')]; a,b=(int(sys.argv[4]),int(sys.argv[5])) if len(sys.argv)>5 else (217,859)
info={}; cur=None
for l in open(rec,errors='replace'):
    m=re.match(r'F pass (\d+) (\w+) (\S+)(.*)',l)
    if m: cur=int(m[1]); info[cur]={'k':m[2],'vs':m[3],'l':l,'st':'','s':'?','im':[]}; continue
    if cur is None: continue
    if l.startswith('F   state'): info[cur]['st']=l
    elif 'samples passed' in l: m=re.search(r'passed: (\d+)',l); info[cur]['s']=m[1] if m else '?'
    elif l.startswith('F   sampled'): t=l.split(); info[cur]['im'].append(t[2][-8:]+':'+t[3]+':'+t[8][:9])
files={}
for n in os.listdir(D):
    m=re.match(r'(\d+)_draw_([0-9a-f]+)_640x360_D32SfloatS8Uint_\d+\.raw',n)
    if m: files[int(m[1])]=n
W=640; prev=None
def box(n):
    d=open(D+'/'+files[n],'rb').read(); return [d[(y*W+x0)*4:(y*W+x1)*4] for y in range(y0,y1)]
for n in sorted(files):
    if not a<=n<=b: continue
    c=box(n)
    if prev:
        ch=[(x,y) for y,(p,q) in enumerate(zip(prev,c)) if p!=q for x in range(x1-x0) if p[x*4:x*4+4]!=q[x*4:x*4+4]]
        if ch or (len(sys.argv)>6 and str(n) in sys.argv[6].split(',')):
            i=info[n]; st=re.search(r'indices (\d+) instances (\d+)',i['st']); z=re.search(r'z test (\d) write (\d) func (\d)',i['st']); xs=[p[0] for p in ch]; ys=[p[1] for p in ch]
            print(n,'changed',len(ch),'box',(x0+min(xs),y0+min(ys),x0+max(xs),y0+max(ys)) if ch else '','idx',st[1]+'x'+st[2] if st else '?','z',''.join(z.groups()) if z else '?','passed',i['s'],'vs',i['vs'],' '.join(re.findall(r' (0x[0-9a-f]{7,8})(?= )',i['l'])[1:2]),' '.join(i['im'])[:120])
    prev=c
