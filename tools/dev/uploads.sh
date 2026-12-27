#!/bin/bash
# uploads.sh <name> [VAR=VAL...]: Ellie's room, standing: which images are filled anew again and again, and why (SHADPS4_UPLOAD_STATS), with speed as in looks.sh
R=$HOME/Progetti/TLOU2-ARM; S=$R/work/s; cd $R; n=$1; shift
until ! pgrep -f '^[^ ]*/shadps4 -g ' >/dev/null; do sleep 2; done; sleep 50; [ -e $XDG_RUNTIME_DIR/tlou2-user-plays ] && exit
frames() { echo $(($(stat -L -c %s work/light/$n.rgb 2>/dev/null || echo 0)/43200)); }
rm -f work/light/$n.rgb $S/$n.log; SECS=420 bash $S/scene.sh $n testhome.tpl SHADPS4_NATIVE_MODULE=$R/opt/rx/test/use/librx_game.so SHADPS4_UPLOAD_STATS=1 SHADPS4_PASS_ENDS=1 SHADPS4_BARRIER_STATS=1 SHADPS4_AUTO_SCREENSHOT=60 "$@" > $S/$n.out 2>&1 & T=$!
until [ $(frames) -ge 4500 ]; do sleep 2; kill -0 $T || exit 1; done; sleep 42
sed 's/\x1b\[[0-9;]*m//g' "$(cat $S/$n.log)" > /var/tmp/$n.all; grep -a "\[stats\]" /var/tmp/$n.all | tail -18 > $S/$n.st; bash $S/stop.sh >/dev/null; wait $T
python3 -I - $n $S/$n.st <<'P'
import re,sys,statistics as s
t=open(sys.argv[2],errors='replace').read().split('\n'); g=lambda p:[float(m[1]) for l in t for m in [re.search(p,l)] if m]
f=g(r'\[stats\] ([\d.]+) fps'); d=g(r'draws (\d+)'); m=g(r'([\d.]+) Mc'); x=g(r'textures ([\d.]+)'); print('%s: %.1f fps (%.1f..%.1f), %d draws, %s Mcycles, %.1f textures a frame'%(sys.argv[1],s.mean(f),min(f),max(f),s.mean(d),'%.1f'%s.mean(m) if m else '-',s.mean(x) if x else -1))
P
python3 -I - /var/tmp/$n.all <<'P'
import re,sys
b=[]
for l in open(sys.argv[1],errors='replace'):
    if '[upload] ' not in l: continue
    x=l.split('[upload] ')[1].strip()
    if ' uploads, ' in x: b.append([x])
    elif b: b[-1].append(x)
for q in b[-2:]:
    print(q[0]); r=sorted(q[1:],key=lambda x:-int(x[1:].split()[0])); print('\n'.join('  '+x[:200] for x in r[:28]))
P
