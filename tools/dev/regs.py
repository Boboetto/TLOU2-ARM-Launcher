"""regs.py <tid> <n>: stops the thread for a moment n times and prints its registers (then lets it go on)"""
import ctypes,sys,struct,os,time
t=int(sys.argv[1]); n=int(sys.argv[2]); L=ctypes.CDLL(None,use_errno=True); L.ptrace.argtypes=[ctypes.c_long]*4; L.ptrace.restype=ctypes.c_long
class V(ctypes.Structure): _fields_=[('b',ctypes.c_void_p),('l',ctypes.c_size_t)]
def pt(r,a=0,d=0):
    x=L.ptrace(r,t,a,d)
    if x<0: raise OSError(ctypes.get_errno(),hex(r))
pt(0x4206)
try:
    for i in range(n):
        pt(0x4207); os.waitpid(t,0x40000000)
        b=ctypes.create_string_buffer(272); v=V(ctypes.addressof(b),272); pt(0x4204,1,ctypes.addressof(v)); r=struct.unpack('<34Q',b.raw)
        f=ctypes.create_string_buffer(528); v=V(ctypes.addressof(f),528); pt(0x4204,2,ctypes.addressof(v)); fpsr,fpcr=struct.unpack_from('<II',f.raw,512)
        print('pc',hex(r[32]),'sp',hex(r[31]),'fpcr',hex(fpcr),'fpsr',hex(fpsr)); 
        if i==0: print(' '.join(f'x{k}={r[k]:x}' for k in range(31)))
        pt(7); time.sleep(0.003)
finally:
    pt(0x4207); os.waitpid(t,0x40000000); pt(17)
