import os,struct,sys,subprocess; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from sn import load,isnan
T=os.environ.get('WORK','/var/tmp/replay')+'/'; M='/var/tmp/ropesnap/m/'; P='/var/home/armada/Progetti/TLOU2-ARM/'
spv=os.environ.get('V',T+'v/base.spv')
for n in sys.argv[1:]:
    subprocess.run(['python3',os.path.dirname(os.path.abspath(__file__))+'/mkcap.py',M+n+'.snap',M+n+'.cap'],check=True)
    r=subprocess.run(['timeout','40',P+'work/s/cap/cap',M+n+'.cap',spv],env=dict(os.environ,VK_DRIVER_FILES=P+'opt/turnip/icd.json',RUNS='1',OUT=M+n),capture_output=True,text=True).stdout.strip().split('\n')[-1]
    new=open(f'{M}{n}_0_b0.bin','rb').read(); w=struct.unpack(f'<{len(new)//4}I',new)
    x=[i for i in range(len(w)) if isnan(w[i]) and i%5<3]
    # the CPU's version of the same call: put the GPU's new result into the snapshot, the tool compares
    b=bytearray(open(M+n+'.snap','rb').read()); o=104; first=None
    while o+24<=len(b):
        k,ad,s=struct.unpack_from('<QQQ',b,o); o+=24
        if k==1 and first is None: first=ad
        if k==2: b[o:o+s]=open(f'{M}{n}_0_b{0 if ad==first else 7}.bin','rb').read()[:s]
        o+=s
    open(M+n+'.x.snap','wb').write(b)
    c=subprocess.run(['taskset','-c','3-6',P+'work/s/gcn/snap',M+n+'.x.snap'],capture_output=True,text=True).stdout.strip().split('\n')
    print(n,'| points NaN on the GPU',len(x)//3,'first',x[:1],'|',r.split('best')[1][:12],'|',c[1].strip()[:170])
