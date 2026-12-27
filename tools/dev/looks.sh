#!/bin/bash
# looks.sh <game library>: Ellie's room at the same moment at three levels: 540 lines, 480 lines, 480 lines with the light mode. For each: speed over 40 s of standing still and the last pictures
R=$HOME/Progetti/TLOU2-ARM; S=$R/work/s; cd $R; so=$1
L="shadows,cs=5232956ba8172b41,cs=5232956bc8256b0b,cs=5232956b2db52d22"; L=${L//,/ }
frames() { echo $(($(stat -c %s work/light/$1.rgb 2>/dev/null || echo 0)/43200)); }
one() { n=$1; shift; until ! pgrep -f '^[^ ]*/shadps4 -g ' >/dev/null; do sleep 2; done; sleep 50; [ -e $XDG_RUNTIME_DIR/tlou2-user-plays ] && exit
 rm -f work/light/$n.rgb $S/$n.log; SECS=420 bash $S/scene.sh $n testhome.tpl SHADPS4_NATIVE_MODULE=$so SHADPS4_PASS_ENDS=1 SHADPS4_BARRIER_STATS=1 SHADPS4_AUTO_SCREENSHOT=25 "$@" > $S/$n.out 2>&1 & T=$!
 until [ $(frames $n) -ge 4500 ]; do sleep 2; kill -0 $T || { echo "$n: ended early"; return; }; done; sleep 42
 sed 's/\x1b\[[0-9;]*m//g' "$(cat $S/$n.log)" | grep -a "\[stats\]" | tail -18 > $S/$n.st; bash $S/stop.sh >/dev/null; wait $T
 python3 -I - $n $S/$n.st <<'P'
import re,sys,statistics as s
t=open(sys.argv[2],errors='replace').read().split('\n'); g=lambda p:[float(m[1]) for l in t for m in [re.search(p,l)] if m]
f=g(r'\[stats\] ([\d.]+) fps'); d=g(r'draws (\d+)'); m=g(r'([\d.]+) Mc'); print('%s: %.1f fps (%.1f..%.1f), %d draws, %s Mcycles, %d samples'%(sys.argv[1],s.mean(f),min(f),max(f),s.mean(d),'%.1f'%s.mean(m) if m else '-',len(f)))
P
 tail -3 $S/$n.pics; }
one pr540; one pr480 SHADPS4_GAME_HEIGHT=480; one pr480l SHADPS4_GAME_HEIGHT=480 "SHADPS4_LEAVE_OUT=$L"; date +%T
