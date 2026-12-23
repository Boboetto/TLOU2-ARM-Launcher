#!/bin/bash
# flash.sh <name> [VAR=VAL...]: opening film up to Ellie's close-up, where single frames flash. MODE=move: records ROUNDS (12) frames one after the other while the film goes on (work/frames/<name>-dump, r2, r3...); MODE=watch: only films the scene; then lists the pictures that differ
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; cd ~/Progetti/TLOU2-ARM; n=$1; shift; D=$PWD/work/frames/$n-dump; mkdir -p $D
while pgrep -f '^[^ ]*/shadps4 -g ' >/dev/null; do sleep 1; done
rm -f $S/$n.log; (SECS=260 bash $S/intro.sh $n SHADPS4_DUMP_FRAME_DIR=$D SHADPS4_DUMP_SKIP=${SKIP:-1850} "$@" > $S/$n.iout 2>&1 &)
mine() { [ -f $S/$n.log ] && [ "$(ls -t logs/run-*.out.log | head -1)" = "$(cat $S/$n.log)" ] && pgrep -f '^[^ ]*/shadps4 -g ' >/dev/null; }
for i in $(seq 75); do sleep 2; mine && break; done; mine || { echo "the game is not running"; exit 1; }
python3 -I $S/cue2.py work/light/$n.rgb $D/seen 220 & c=$!; while kill -0 $c 2>/dev/null; do sleep 1; mine || { kill $c; echo "the game has ended"; exit 1; }; done
[ -f $D/seen ] || { echo "scene not seen"; mine && bash $S/stop.sh; exit 1; }
L=$(cat $S/$n.log)
if [ "$MODE" = move ]; then
  for k in $(seq ${ROUNDS:-12}); do e=$(grep -ac "\[frame\] end" $L); touch $D/go; for i in $(seq 1 200); do sleep 0.1; [ $(grep -ac "\[frame\] end" $L) -gt $e ] && break; done; done; date +"recorded %T"; du -sh $D
else sleep ${HOLD:-9}; fi
mine && bash $S/stop.sh; pkill -f "$S/(score|intro).sh $n "
python3 -I - work/light/$n.rgb <<'P'
import sys,os
F=sys.argv[1]; Z=43200; n=os.path.getsize(F)//Z; f=open(F,'rb')
def g(i): f.seek(i*Z); return f.read(Z)
def sky(b): return sum(b[(y*160+x)*3] for y in range(0,16,3) for x in range(40,120,4))/120
p={i:g(i) for i in range(2300,n)}; street=[i for i in p if sky(p[i])>185]
if not street: print('no street'); sys.exit()
a=max(i for i in street if i<street[0]+260)+1; d=lambda x,y: sum(abs(u-v) for u,v in zip(x[::11],y[::11]))/(Z/11)
e=next((i for i in range(a+3,n) if d(p[i],p[i-1])>40),n); up=lambda b: sum(b[(y*160+x)*3+1] for y in range(0,60,3) for x in range(110,158,3))/320
u={i:up(p[i]) for i in range(a,e)}; m=sorted(u.values())[len(u)//2]
print('scene: pictures %d-%d; brighter than usual (%.0f):'%(a,e,m),' '.join('%d:%+.0f'%(i,u[i]-m) for i in u if abs(u[i]-m)>4) or 'none')
P
