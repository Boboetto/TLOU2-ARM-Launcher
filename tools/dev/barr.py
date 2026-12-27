# barr.py <log> [hash part ...]: barriers per frame from the last [barriers] line: by reason, by shader, and those of the named shaders
import re,sys,collections
L=[l for l in open(sys.argv[1],errors='replace') if '[barriers]' in l]; print(len(L),'reports'); l=L[-1]
r=re.findall(r' (0x[0-9a-f]+):([ib])([0-9a-f]+):([\d.]+)',l); why=collections.Counter(); sh=collections.Counter()
for h,k,w,n in r: why[k+w]+=float(n); sh[h]+=float(n)
print('sum %.0f'%sum(why.values()),'by reason:',', '.join('%s %.1f'%x for x in why.most_common(14)))
print('by shader:',', '.join('%s %.1f'%x for x in sh.most_common(24)))
for h,k,w,n in r:
    if any(p in h for p in sys.argv[2:]): print(h,k,w,n)
