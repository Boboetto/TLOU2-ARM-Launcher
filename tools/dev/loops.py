# loops.py <folder>: shaders with loops around "first lane" (waterfalls), by stage
import struct,glob,sys,collections,os
st=collections.defaultdict(lambda:[0,0,0,0]); top=[]
names={0:'vertex',4:'fragment',5:'compute',3:'geometry',1:'tesc',2:'tese'}
for f in glob.glob(sys.argv[1]+'/*_0.spv'):
    d=open(f,'rb').read(); w=struct.unpack('<%dI'%(len(d)//4),d); i=5; loops=first=0; stage=-1; guard=0
    while i<len(w):
        n=w[i]>>16; op=w[i]&0xffff
        if op==15: stage=w[i+1]
        elif op==246: loops+=1
        elif op==338: first+=1
        i+=n or 1
    s=st[names.get(stage,stage)]; s[0]+=1; s[1]+=loops>0; s[2]+=first>0 and loops>0; s[3]+=min(first,loops)
    top.append((min(first,loops),names.get(stage,stage),os.path.basename(f)))
for k,v in st.items(): print(k,'shaders',v[0],'with loops',v[1],'with first-lane loops',v[2],'such loops',v[3])
top.sort(reverse=True); print(top[:12]); print(collections.Counter((t[1],t[0]) for t in top if t[0]).most_common(30))
