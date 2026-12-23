#!/bin/bash
# split.sh <name> <seconds>: heavy scene, each merged shader in turns with and without merging; cycles "saved" = merging costs more
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; cd ~/Progetti/TLOU2-ARM; n=$1; secs=$2; : > $S/$n.live
(DUR=$((secs+240)) SECS=$secs bash $S/score.sh $n VK_DRIVER_FILES=$PWD/opt/turnip/icd.json TU_DEBUG=sysmem SHADPS4_LOG_MERGE=1 SHADPS4_LIGHT_WATCH=25 SHADPS4_LIGHT_FILE=$PWD/work/light/$n.rgb SHADPS4_COST_LIVE=$S/$n.live > $S/$n.score 2>&1 &)
for i in $(seq 150); do sleep 2; grep -qE "^[0-9]{2}:[0-9]{2}:" $S/$n.score && break; grep -q "ended\|busy" $S/$n.score && exit 1; done
sleep 10; echo splits > $S/$n.live; while ! grep -q "hottest\|ended" $S/$n.score; do sleep 3; done; python3 -I $S/cost.py $(cat $S/$n.log) 80
