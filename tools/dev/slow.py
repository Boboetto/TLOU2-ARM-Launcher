# slow.py <plain log>: for each second of statistics: fps, CPU ms, idle, GPU cycles, new shaders and pipelines compiled in it
import re,sys
c={'spv':0,'pipe':0,'img':0}; out=[]
for l in open(sys.argv[1],errors='replace'):
    if 'Compiling' in l or 'CompileModule' in l or 'Shader 0x' in l or 'vk_pipeline_cache' in l: c['spv']+=1
    if 'Pipeline' in l and 'reat' in l: c['pipe']+=1
    if 'upload' in l.lower(): c['img']+=1
    m=re.search(r'\[stats\] ([\d.]+) fps, (\d+) ms/frame: cpu (\d+) idle (\d+)',l)
    if m:
        g=re.search(r'gpu ([\d.]+) Mcycles',l); k=re.search(r'in the kernel ([\d.]+)',l); s=re.search(r'by the GPU x[\d.]+ ([\d.]+) ms, by the CPU x[\d.]+ ([\d.]+)',l); f=re.search(r'fault x\d+ ([\d.]+)',l); v=re.search(r'vertices (\d+)k colour (\d+)k depth',l); n=re.search(r'buffers (\d+) again (\d+) new',l)
        out.append((m[1],m[2],m[3],m[4],g and g[1],k and k[1],s and s[1],s and s[2],f and f[1],n and n[2],c['spv'],c['pipe'],c['img'])); c=dict.fromkeys(c,0)
print('fps ms cpu idle Mcyc kernel stallGPU stallCPU fault newbuf shaderlines pipelines uploads')
for o in out[-int(sys.argv[2]) if len(sys.argv)>2 else 0:]: print(*o)
