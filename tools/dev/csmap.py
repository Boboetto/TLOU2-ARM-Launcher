import subprocess,re,glob,os
from concurrent.futures import ThreadPoolExecutor
S='work/s'; C=os.path.expanduser('~/.local/share/shadPS4/cache/CUSA10249-arm64/')
cs=set(l.split()[k] for l in subprocess.run(['python3','-I',S+'/cslist.py'],capture_output=True,text=True).stdout.split('\n') for k in range(4,len(l.split())))
env=dict(os.environ,IR3_SHADER_DEBUG='cs')
def go(f):
    t=subprocess.run([S+'/shstat/shstat',f],capture_output=True,text=True,env=env,timeout=60); m=re.search(r'blake3 (\w{10})',t.stdout+t.stderr); st=[l.split('\t') for l in t.stdout.split('\n') if l.startswith('0x')]
    return m and m[1],os.path.basename(f),st[0][2] if st else '?'
fs=[f for f in glob.glob(C+'0x*.spv') if os.path.basename(f)[2:18].lstrip('0') in cs]
with ThreadPoolExecutor(4) as e: r=[x for x in e.map(go,fs) if x[0]]
open(S+'/csmap.txt','w').write(''.join(f'{a} {b} {c}\n' for a,b,c in sorted(r))); print(len(fs),len(r))
