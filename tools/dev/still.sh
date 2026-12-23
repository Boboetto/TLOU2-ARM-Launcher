#!/bin/bash
# still.sh <name> <file with variants> [VAR=VAL...]: garage scene, pauses the game there (Options), then what each line of the file saves on the GPU in the still picture
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; cd ~/Progetti/TLOU2-ARM; n=$1; v=$2; shift 2; : > $S/$n.live; secs=${SECS:-105}
(DUR=$((secs+240)) SECS=$secs bash $S/score.sh $n VK_DRIVER_FILES=$PWD/opt/turnip/icd.json TU_DEBUG=sysmem SHADPS4_NATIVE_MODULE=$PWD/opt/rx/test/librx_final.so SHADPS4_LOD_SCALE=1.5 SHADPS4_COST_LIVE=$S/$n.live SHADPS4_COST_FRAMES=${FRAMES:-10} SHADPS4_SAMPLE_GPU_THREAD=/var/tmp/$n.smp SHADPS4_AUTO_SCREENSHOT=5 "$@" > $S/$n.score 2>&1 &)
for i in $(seq 150); do sleep 2; grep -qE "^[0-9]{2}:[0-9]{2}:" $S/$n.score && break; grep -q "ended\|busy" $S/$n.score && exit 1; done
sleep ${AT:-12}; P=$(pgrep -f '^[^ ]*/shadps4 -g ' | head -1); cp /proc/$P/maps $S/$n.maps; cp --sparse=always /var/tmp/$n.smp /var/tmp/$n.run.smp
echo options > $S/press; sleep 9; cp $v $S/$n.live
while ! grep -q "hottest\|ended" $S/$n.score; do sleep 2; done; python3 -I $S/cost.py $(cat $S/$n.log) 80; tail -1 $S/$n.score
