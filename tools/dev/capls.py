# ls.py <file.cap>: lists the pieces of a saved dispatch
import struct,sys
d=open(sys.argv[1],'rb').read(); i=0; words={'INFO':6,'PUSH':0,'MEMO':3,'BUFF':3,'NONE':3,'IMAG':27,'SAMP':17,'BIGB':5}
while i<len(d):
    t=d[i:i+4].decode(); s=struct.unpack_from('<I',d,i+4)[0]
    if t=='ENDE': break
    n=words[t]; w=struct.unpack_from(f'<{n}I',d,i+8); data=d[i+8+4*n:i+8+s]
    x=' '.join(hex(v) for v in w[:12]); nz=sum(data[k:k+4]!=b'\0\0\0\0' for k in range(0,min(len(data),1<<20),4))
    print(t,x,'data',len(data),'nonzero words',nz)
    if t=='BUFF' and w[2]==6: print('   ',' '.join(f'{v:x}' for v in struct.unpack_from(f'<{min(len(data)//4,48)}I',data)))
    i+=8+((s+3)&~3)
