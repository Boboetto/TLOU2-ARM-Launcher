#!/bin/bash
# gcost.sh <name> <file with variants> [seconds]: garage scene, then what each line of the file saves on the GPU (SHADPS4_COST_LIVE)
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; cd ~/Progetti/TLOU2-ARM; n=$1; secs=${3:-130}; : > $S/$n.live
(DUR=$((secs+260)) SECS=$secs bash $S/score.sh $n VK_DRIVER_FILES=$PWD/opt/turnip/icd.json TU_DEBUG=sysmem SHADPS4_NATIVE_MODULE=$PWD/opt/rx/test/librx_icon4.so SHADPS4_LOD_SCALE=1.5 SHADPS4_COST_LIVE=$S/$n.live SHADPS4_COST_FRAMES=${FRAMES:-16} "${@:4}" > $S/$n.score 2>&1 &)
for i in $(seq 150); do sleep 2; grep -qE "^[0-9]{2}:[0-9]{2}:" $S/$n.score && break; grep -q "ended\|busy" $S/$n.score && exit 1; done
L=$(cat $S/$n.log); sleep 8; cp "$2" $S/$n.live
while ! grep -q "hottest\|ended" $S/$n.score; do sleep 3; done; python3 -I $S/cost.py $L 70; tail -2 $S/$n.score
