#!/bin/bash
# garage.sh <name> [VAR=VAL...]: autosave scene up to the empty view in the garage, there detail level 1 / 1.5 in turns and one dumped frame
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; cd ~/Progetti/TLOU2-ARM; n=$1; shift; mkdir -p work/light work/frames/$n-dump; echo 1.5 > $S/$n.lod
(DUR=${DUR:-330} SECS=${SECS:-70} bash $S/score.sh $n VK_DRIVER_FILES=$PWD/opt/turnip/icd.json TU_DEBUG=sysmem SHADPS4_NATIVE_MODULE=$PWD/opt/rx/test/librx_lod2.so SHADPS4_LOD_FILE=$S/$n.lod SHADPS4_AUTO_SCREENSHOT=5 SHADPS4_LIGHT_WATCH=25 SHADPS4_LIGHT_FILE=$PWD/work/light/$n.rgb SHADPS4_DUMP_FRAME_DIR=$PWD/work/frames/$n-dump "$@" > $S/$n.score 2>&1 &)
sleep 20; python3 -I $S/garage.py work/light/$n.rgb $S/$n.lod work/frames/$n-dump 300
while ! grep -q "hottest\|ended\|^waits" $S/$n.score; do sleep 2; done; tail -5 $S/$n.score | cut -c1-300; ls work/frames/$n-dump | wc -l
