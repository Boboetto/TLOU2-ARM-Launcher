"""late.py <frame record> <from> <to>: draws of a recorded frame with depth test, stencil, samples passed, targets, shaders"""
import re,sys
a,b=int(sys.argv[2]),int(sys.argv[3]); cur=None; P=[]
for l in open(sys.argv[1],errors='replace'):
    m=re.match(r'F pass (\d+) (\w+) (\S+)',l)
    if m: cur={'n':int(m[1]),'k':m[2],'vs':m[3],'l':l,'t':[],'im':[],'st':'','s':'?'}; P.append(cur); continue
    if cur is None: continue
    t=l.split()
    if l.startswith('F   target'):
        if t[2][-8:] not in cur['t']: cur['t'].append(t[2][-8:])
    elif l.startswith('F   state'): cur['st']=l[12:].strip()
    elif 'samples passed' in l: m=re.search(r'passed: (\d+)',l); cur['s']=m[1] if m else '?'
    elif l.startswith('F   sampled'): cur['im'].append(t[2][-8:]+':'+t[3])
for p in P:
    if not a<=p['n']<=b: continue
    if p['k']!='DRAW': print(p['n'],p['k'],p['vs']); continue
    st=p['st']; i=re.search(r'indices (\d+) instances (\d+)',st); z=re.search(r'z test (\d) write (\d) func (\d)',st); s=re.search(r'\| (stencil [^|]*)',st); c=re.search(r'cull (\w+)',st)
    sh=re.findall(r' (0x[0-9a-f]{7,8})(?= )',p['l'])
    print(p['n'],'idx',i[1]+'x'+i[2] if i else '?','| z',''.join(z.groups()) if z else '?','|',s[1].strip()[:80] if s else '','| passed',p['s'],'|',' '.join(p['t']),'| vs',p['vs'],'fs',' '.join(x for x in sh if x!=p['vs'])[:22],'|',len(p['im']),'images')
