import struct,sys,math
def load(p):
    b=open(p,'rb').read(); h=struct.unpack('<Q16I3I3II4s',b[:112]) if False else None
    hash,=struct.unpack_from('<Q',b,0); user=struct.unpack_from('<16I',b,8); thr=struct.unpack_from('<3I',b,72); grp=struct.unpack_from('<3I',b,84); st,=struct.unpack_from('<I',b,96)
    o=104; R=[]
    while o+24<=len(b):
        k,a,s=struct.unpack_from('<QQQ',b,o); o+=24; R.append((k,a,s,b[o:o+s])); o+=s
    return hash,user,thr,grp,st,R
def isnan(w): return w&0x7fffffff>0x7f800000 and w!=0xffffffff
if __name__=='__main__':
    for p in sys.argv[1:]:
        h,u,t,g,st,R=load(p); print(p.split('/')[-1],'threads',t,'groups',g,'user',[hex(x) for x in u[:st>>1&31]])
        for k,a,s,d in R:
            w=struct.unpack('<%dI'%(s//4),d[:s//4*4]); n=[i for i,x in enumerate(w) if isnan(x)]
            if k==0: 
                print('  page',hex(a)); continue
            print('  ',['page','before','gpu'][k],hex(a),s,'words',s//4,'NaN',len(n),n[:6],'inf',sum(x&0x7fffffff==0x7f800000 for x in w))
