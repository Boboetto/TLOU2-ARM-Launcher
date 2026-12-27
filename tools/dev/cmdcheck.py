# cmdcheck.py: every vkCmd*/vkQueue* that the emulator uses must go through the command thread (vk_command_thread.cpp); a direct call writes into the command buffer beside that thread and resets the GPU
import re,os,sys
R=sys.argv[1] if len(sys.argv)>1 else 'work/shadPS4'
T=open(R+'/src/video_core/renderer_vulkan/vk_command_thread.cpp').read(); have=set(re.findall(r'(?:SIMPLE\(|WAITING\(|table\.)(vk\w+)',T))
known=set(re.findall(r'PFN_(vkCmd\w+|vkQueue\w+)',open(R+'/externals/vulkan-headers/include/vulkan/vulkan_core.h').read())); low={}
for n in known:
    b=n[5:] if n.startswith('vkCmd') else n[2:]; low[b[0].lower()+b[1:]]=n
use={}
for d,_,fs in os.walk(R+'/src'):
    for f in fs:
        if f.endswith(('.cpp','.h')) and 'command_thread' not in f:
            s=open(os.path.join(d,f),errors='replace').read()
            for m in re.finditer(r'[.>](\w+)\s*\(|\b(vkCmd\w+|vkQueue\w+)\s*\(',s):
                n=low.get(m[1]) if m[1] else m[2]
                if n in known: use.setdefault(n,set()).add(os.path.relpath(os.path.join(d,f),R)+':'+str(s[:m.start()].count('\n')+1))
bad=[n for n in sorted(use) if n not in have]
for n in bad: print('NOT THROUGH THE COMMAND THREAD:',n,sorted(use[n])[:4])
print(len(use),'used,',len(bad),'missing'); sys.exit(bool(bad))
