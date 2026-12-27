# cpleaf.py <name> <thread name part>: what a thread of the emulator does (leaf and callers) in cpath.sh's record
import sys,re,collections
f=open('/var/tmp/%s.scr'%sys.argv[1],errors='replace'); want=sys.argv[2]; L=collections.Counter(); I=collections.Counter(); n=0; cur=None
def flush():
    global n
    if cur: n+=1; L[cur[0][:90]]+=1; [I.update([x]) for x in {y[:90] for y in cur}]
for l in f:
    m=re.match(r'\s*(\S.*?) +(\d+) +\[(\d+)\] +(\d+\.\d+): +(.*)',l)
    if m: flush(); cur=[] if want in m[1] and 'cpu-clock' in m[5] else None
    elif cur is not None and l.strip(): p=l.strip().split(' ',1); cur.append(p[1] if len(p)>1 else '?')
flush(); print(n,'samples')
for k,v in L.most_common(12): print('%5.1f %s'%(v*100/n,k))
print('--'); [print('%5.1f %s'%(v*100/n,k)) for k,v in I.most_common(22)]
