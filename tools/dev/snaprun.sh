#!/bin/bash
# snaprun.sh <name> <stage> <hash> <folder> [VAR=VAL...]: goes to a stage and compares every call of one compute program on the CPU and the GPU; ends 25 s after its first call
R=/var/home/armada/Progetti/TLOU2-ARM; S=$R/work/s; cd $R; n=$1; st=$2; h=$3; f=$4; shift 4
[ -e $XDG_RUNTIME_DIR/tlou2-user-plays ] && exit; pgrep -f '^[^ ]*/shadps4 -g ' >/dev/null && { echo "a game runs"; exit; }; sleep ${REST:-45}
T=teststage-$n.tpl; python3 -I $S/stage.py make testgarage.tpl $st $T || exit 1; rm -f $S/$n.log
SECS=420 bash $S/scene.sh $n $T SHADPS4_CPU_SHADERS=check SHADPS4_CPU_CHECK_ONLY=$h SHADPS4_CPU_SNAPSHOT=$f SHADPS4_EMPTY=1 SHADPS4_AUTO_SCREENSHOT=1000 "$@" > $S/$n.out 2>&1 & P=$!
until [ -s $S/$n.log ] || ! kill -0 $P 2>/dev/null; do sleep 1; done; L=$(cat $S/$n.log)
while kill -0 $P 2>/dev/null; do sleep 1; tail -c 300000 $L | grep -aqE "\[cpu-cs\] check" && { sleep 25; break; }; done
bash $S/stop.sh >/dev/null; wait $P; sed 's/\x1b\[[0-9;]*m//g' $L | grep -aE "\[cpu-cs\]|\[cloth\]" | head -700 > /var/tmp/$n.nan; wc -l /var/tmp/$n.nan; armada-power profile eco >/dev/null; echo "over $(date +%T)"
