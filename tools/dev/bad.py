"""bad.py <run log>: list of bad single frames: number:usual>value"""
import sys,re
v=[]
for l in open(sys.argv[1],errors='replace'):
    m=re.search(r'\[light\] until frame \d+:([ \d]+)',re.sub(r'\x1b\[[0-9;]*m','',l))
    if m: v+=[int(x) for x in m[1].split()]
o=[]
for i in range(6,len(v)-6):
    w=sorted(v[i-6:i]+v[i+1:i+7]); m=w[6]
    if m>=6 and abs(v[i]-m)>0.2*m and abs(v[i-6]-v[i+6])<0.2*m: o.append((i,m,v[i]))
print(' '.join('%d:%d>%d'%x for x in o)); d=[b[0]-a[0] for a,b in zip(o,o[1:])]; print('gaps',d)
