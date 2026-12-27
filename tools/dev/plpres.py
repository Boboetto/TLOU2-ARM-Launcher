# plpres.py <folder> <film> <from> <to> <x0 x1 y0 y1> <limit> : splits the recorded frames (log number n = film frame n-1) by the brightness of one region into dark and bright,
# then lists passes (programs, targets) and bound images that come only or mostly in one of the two
import sys,os,collections,re
D,film=sys.argv[1:3]; a,b,x0,x1,y0,y1=map(int,sys.argv[3:9]); lim=float(sys.argv[9]); F=43200; h=open(film,'rb')
def m(i):
    h.seek(i*F); p=h.read(F); s=c=0
    for y in range(y0,y1):
        o=(y*160+x0)*3; r=p[o:o+(x1-x0)*3]; s+=sum(r); c+=len(r)
    return s/c
N={}
for l in open('work/s/shnames.txt',errors='replace'):
    w=l.split()
    if len(w)>1: N[w[0]]=w[1]
B=[];G=[]
for n in range(a,b+1):
    if os.path.exists(f'{D}/{n:06}.txt'): (B if m(n-1)<lim else G).append(n)
print('dark',B); print('bright',G)
def load(n):
    dr=collections.Counter(); im=set(); st=[]; ind=''
    for l in open(f'{D}/{n:06}.txt'):
        w=l.split()
        if not w: continue
        if w[0]=='stage': st.append(w[1])
        elif w[0] in('draw','dispatch'):
            T=[re.sub(r'^T[0-9a-f]+','T',x) for x in w if x[0]=='T']
            dr[(w[0],' '.join(N.get(s,s) for s in st),str(len(T)))]+=1
            for x in w[1:]:
                if x[0]=='s' and ':' in x: im.add((N.get(st[-1],st[-1]) if st else '-',re.sub(r'^s[0-9a-f]+','s',x)))
            st=[]
        elif w[0] not in('reads','indices'): dr[(w[0],re.sub(r'\b[0-9a-f]{6,}\b','#',' '.join(w[1:9])),'')]+=1
    return dr,im
LB=[load(n) for n in B]; LG=[load(n) for n in G]
r=[]
keys=set()
for d,_ in LB+LG: keys|=set(d)
for k in keys:
    vb=[d[k] for d,_ in LB]; vg=[d[k] for d,_ in LG]; mb,mg=sum(vb)/len(vb),sum(vg)/len(vg)
    sd=(sum((v-mb)**2 for v in vb)+sum((v-mg)**2 for v in vg))/(len(vb)+len(vg)); r.append((abs(mb-mg)/(sd**.5+.15),mb,mg,k))
r.sort(key=lambda t:-t[0])
print('--- passes and notes: dark mean, bright mean')
for s,mb,mg,k in r[:28]: print('%.1f  %.2f %.2f '%(s,mb,mg),*k)
r=[]; keys=set()
for _,i in LB+LG: keys|=i
for k in keys:
    mb=sum(k in i for _,i in LB)/len(LB); mg=sum(k in i for _,i in LG)/len(LG); r.append((abs(mb-mg),mb,mg,k))
r.sort(key=lambda t:-t[0]); print('--- images')
for s,mb,mg,k in r[:22]: print('%.2f %.2f '%(mb,mg),*k)
