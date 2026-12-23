#!/bin/bash
# lod.sh <name> <seconds> <scale> [scale...]: heavy scene, background detail in turns: 1, scale, 1, scale2, ... every 7 s; then the table of lod.py
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; cd ~/Progetti/TLOU2-ARM; n=$1; secs=$2; shift 2; echo 1 > $S/$n.lod; mkdir -p work/light
(DUR=$((secs+240)) SECS=$secs bash $S/score.sh $n VK_DRIVER_FILES=$PWD/opt/turnip/icd.json TU_DEBUG=sysmem SHADPS4_NATIVE_MODULE=$PWD/opt/rx/test/librx_lod.so SHADPS4_LOD_FILE=$S/$n.lod SHADPS4_AUTO_SCREENSHOT=7 SHADPS4_LIGHT_WATCH=25 SHADPS4_LIGHT_FILE=$PWD/work/light/$n.rgb $EXTRA > $S/$n.score 2>&1 &)
for i in $(seq 150); do sleep 2; grep -qE "^[0-9]{2}:[0-9]{2}:" $S/$n.score && break; grep -q "ended\|busy" $S/$n.score && { cat $S/$n.score; exit 1; }; done
while ! grep -q "hottest\|ended\|^waits" $S/$n.score; do for x in "$@"; do echo 1 > $S/$n.lod; sleep 7; echo $x > $S/$n.lod; sleep 7; grep -q "hottest\|ended\|^waits" $S/$n.score && break; done; done
cat $S/$n.score | tail -4; python3 -I $S/lod.py $(cat $S/$n.log)
