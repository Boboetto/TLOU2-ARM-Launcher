import os,struct,sys; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from sn import load
h,u,t,g,st,R=load(sys.argv[1]); nu=st>>1&31
pages={a:d for k,a,s,d in R if k==0}
def rd(a): p=pages[a&~4095]; return struct.unpack_from('<I',p,a&4095)[0]
a0=u[0]|u[1]<<32; a1=u[2]|u[3]<<32
flat=list(u[:nu])+[0]*(16-nu)+[rd(a0+4*i) for i in range(11)]+[rd(a1+4*i) for i in range(32)]
out=open(sys.argv[2],'wb')
def piece(tag,w,data):
    data=data+b'\0'*(-len(data)%4); out.write(tag.encode()+struct.pack('<I',4*len(w)+len(data))+struct.pack(f'<{len(w)}I',*w)+data)
piece('INFO',[0,0,0,*g],b''); piece('PUSH',[],b'\0'*56)
b=[x for x in R if x[0]==1]
for i,(k,a,s,d) in enumerate(b): piece('BUFF',[i,0,7],d+b'\0'*(8192 if i==0 else 0))
piece('BUFF',[8,0,6],struct.pack(f'<{len(flat)}I',*flat)); piece('ENDE',[],b'')
if len(sys.argv)>3: print('consts',flat[16:27]); [print('sharp',i//4,[hex(x) for x in flat[27+i:31+i]]) for i in range(0,32,4)]
