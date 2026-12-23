#!/bin/bash
# shrec.sh <name> [VAR=VAL...]: garage scene, then five frames of shadow draws in work/light/<name>.txt (SHADPS4_SHADOW_LOG)
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; cd ~/Progetti/TLOU2-ARM; n=$1; shift
(DUR=300 SECS=${SECS:-22} bash $S/score.sh $n VK_DRIVER_FILES=$PWD/opt/turnip/icd.json TU_DEBUG=sysmem SHADPS4_NATIVE_MODULE=$PWD/opt/rx/test/librx_final.so SHADPS4_LOD_SCALE=1.5 SHADPS4_SHADOW_LOG=$PWD/work/light/$n.txt SHADPS4_AUTO_SCREENSHOT=10 "$@" > $S/$n.score 2>&1 &)
for i in $(seq 110); do sleep 2; grep -qE "^[0-9]{2}:[0-9]{2}:" $S/$n.score && break; done; sleep 14; touch work/light/$n.txt.go
while ! grep -q "hottest\|ended" $S/$n.score; do sleep 2; done; tail -2 $S/$n.score | cut -c1-300; ls -la work/light/$n.txt
