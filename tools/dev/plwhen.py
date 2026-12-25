"""plwhen.py <folder> <film> <bad,bad,...>: per logged frame, how many G-buffer and shadow draws came before/after the light cull, with the film's brightness"""
import sys,os,re,glob
D,film=sys.argv[1:3]; bad={int(x) for x in sys.argv[3].split(',')}
N=dict(l.strip().split(' ',1) for l in open('work/s/shnames.txt'))
F=open(film,'rb')
def light(n):
    F.seek(n*43200); b=F.read(43200); return sum(b)/max(1,len(b))
rows={}
for p in sorted(glob.glob(D+'/*.txt')):
    n=int(os.path.basename(p)[:6]); last=[];g=s=0;at={}
    for l in open(p):
        w=l.split()
        if not w: continue
        if w[0]=='stage': last.append(w[1])
        elif w[0]=='draw':
            t=' '.join(x for x in w[1:] if x[0]=='T' and ':' in x)
            if '960x540x1.130' in t or '960x540x1.95' in t: g+=1
            elif 'x1.124' in t: s+=1
            last=[]
        elif w[0]=='dispatch':
            for h in last:
                k=N.get(h,'')
                for key in ('CS_DeferredLightCull','CS_DeferredDispatcher-8x8','CS_SpecularIblCull','Cs_DownsampleDepthMinMaxFullRes'):
                    if k==key: at.setdefault(key,(g,s))
            last=[]
    rows[n]=(at,g,s)
for n,(at,g,s) in rows.items():
    c=at.get('CS_DeferredLightCull'); d=at.get('Cs_DownsampleDepthMinMaxFullRes'); e=at.get('CS_DeferredDispatcher-8x8')
    print(n,'BAD' if n in bad else '   ',f'{light(n):6.1f}','cull after',c,'of',(g,s),'minmax',d,'dispatcher',e)
