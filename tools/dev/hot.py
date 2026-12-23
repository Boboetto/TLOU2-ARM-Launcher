"""hot.py <maps> <perf data> <symbol part> [n]: hottest instructions of a function of shadps4 (self samples of the command thread), with some lines of code around"""
import re,sys,subprocess,collections,os
maps,data,name=sys.argv[1:4]; n=int(sys.argv[4]) if len(sys.argv)>4 else 14
R=os.path.expanduser("~/Progetti/TLOU2-ARM"); B=R+"/opt/shadps4-arm64/shadps4"
base=min(int(l.split("-")[0],16) for l in open(maps) if l.rstrip().endswith("/shadps4-arm64/shadps4") or l.rstrip().endswith("/shadps4"))
env=dict(os.environ,LD_LIBRARY_PATH=R+"/opt/perf/lib")
out=subprocess.run([R+"/opt/perf/perf","script","-i",data,"-F","tid,ip","-G"],env=env,capture_output=True,text=True).stdout
c=collections.Counter(); tot=0
for l in out.splitlines():
    p=l.split()
    if len(p)>=2:
        try: a=int(p[1],16)
        except ValueError: continue
        tot+=1; c[a-base]+=1
print("samples",tot,"base",hex(base)); import pickle; pickle.dump((c,tot),open("work/scratch/hot.pkl","wb"))
