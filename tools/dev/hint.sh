#!/bin/bash
# hint.sh <name> [VAR=VAL...]: garage scene; presses cross shortly there so that the hint to skip the film shows, a picture every second
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; cd ~/Progetti/TLOU2-ARM; n=$1; shift; touch /var/tmp/$n.start
(DUR=330 SECS=${SECS:-34} bash $S/score.sh $n VK_DRIVER_FILES=$PWD/opt/turnip/icd.json TU_DEBUG=sysmem SHADPS4_NATIVE_MODULE=$PWD/opt/rx/test/librx_final.so SHADPS4_LOD_SCALE=1.5 SHADPS4_AUTO_SCREENSHOT=1 "$@" > $S/$n.score 2>&1 &)
for i in $(seq 150); do sleep 2; grep -qE "^[0-9]{2}:[0-9]{2}:" $S/$n.score && break; grep -q "ended\|busy" $S/$n.score && exit 1; done
sleep 8; date +"pressed %T"; echo ${KEY:-triangle} > $S/press; sleep 8; date +"pressed again %T"; echo ${KEY:-triangle} > $S/press
while ! grep -q "hottest\|ended" $S/$n.score; do sleep 2; done; tail -1 $S/$n.score
find ~/.local/share/shadPS4/screenshots -name '*game*' -newer /var/tmp/$n.start | sort > $S/$n.pics; wc -l < $S/$n.pics
