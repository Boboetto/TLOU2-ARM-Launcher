# fifo.py <fifo> <out> <go file> <MB>: reads the driver's trace; keeps nothing until the go file exists
import sys,os
f=open(sys.argv[1],'rb',buffering=1<<20); go=sys.argv[3]; want=int(sys.argv[4])<<20; out=None; got=0
while True:
    b=f.read1(1<<20)
    if not b: break
    if out is None and got==0 and os.path.exists(go): out=open(sys.argv[2],'wb')
    if out:
        out.write(b); got+=len(b)
        if got>=want: out.close(); out=None
if out: out.close()
