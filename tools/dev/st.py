# st.py <log> [last n]: one line per [stats]
import re,sys
n=int(sys.argv[2]) if len(sys.argv)>2 else 12; r=[]
print('  fps draws  rend idle  dec idle  byGPU byCPU prepared   old again/fail  Mcyc  GPUms')
for l in open(sys.argv[1],errors='replace'):
    if '[stats]' not in l: continue
    l=re.sub(r'\x1b\[[0-9;]*m','',l); g=lambda p:(re.search(p,l) or [0,'-'])[1]
    r.append(f"{g(r'([\d.]+) fps'):>5} {g(r'draws (\d+)'):>5} {g(r': cpu (\d+)'):>5} {g(r': cpu \d+ idle (\d+)'):>4} {g(r'decoder cpu (\d+)'):>4} {g(r'decoder cpu \d+ idle (\d+)'):>4} {g(r'by the GPU x[\d.]+ ([\d.]+)'):>6} {g(r'by the CPU x[\d.]+ ([\d.]+)'):>5} {g(r'prepared (\d+)'):>5}/{g(r'prepared \d+ of (\d+)'):<5} {g(r', (\d+) outdated'):>4} {g(r'(\d+) written since'):>4}/{g(r'(\d+) failed'):<5} {g(r'gpu ([\d.]+) M'):>5} {g(r'Mcycles, ([\d.]+)'):>5}")
print('\n'.join(r[-n:]))
