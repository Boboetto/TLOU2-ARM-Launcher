"""light.py <run log>: frames whose brightness drops (or jumps) for less than 4 frames, in dark and in bright scenes"""
import sys,re
v=[]
for l in open(sys.argv[1],errors='replace'):
    m=re.search(r'\[light\] until frame \d+:([ \d]+)',re.sub(r'\x1b\[[0-9;]*m','',l))
    if m: v+=[int(x) for x in m[1].split()]
def med(a): a=sorted(a); return a[len(a)//2]
n={'dark':0,'bright':0}; bad={'dark':0,'bright':0}; where=[]
for i in range(6,len(v)-6):
    w=v[i-6:i]+v[i+1:i+7]; m=med(w)
    if m<6 or max(w)-min(w)>0.9*max(w)+99: continue
    k='dark' if m<30 else 'bright'; n[k]+=1
    if abs(v[i]-m)>0.2*m and abs(v[i-6]-v[i+6])<0.2*m: bad[k]+=1; where.append((i+1,m,v[i]))
print(f"frames {len(v)} | dark {bad['dark']}/{n['dark']} ({100*bad['dark']/max(1,n['dark']):.1f}%) | bright {bad['bright']}/{n['bright']}", where[-6:])
