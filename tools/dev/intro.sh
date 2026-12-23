#!/bin/bash
# intro.sh <name> [VAR=VAL...]: the opening film of the prologue (Joel's guitar, memories, ride): small film of 25 pictures a second and a full picture every 3 s, for flicker; SECS (150) after the menu
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; cd ~/Progetti/TLOU2-ARM; n=$1; shift; touch /var/tmp/$n.start
TPL=testintro.tpl SOON=1 DUR=$((${SECS:-150}+240)) SECS=${SECS:-150} bash $S/score.sh $n VK_DRIVER_FILES=$PWD/opt/turnip/icd.json TU_DEBUG=sysmem SHADPS4_NATIVE_MODULE=$PWD/opt/rx/test/librx_final.so SHADPS4_LOD_SCALE=1.5 SHADPS4_AUTO_SCREENSHOT=3 SHADPS4_LIGHT_WATCH=25 SHADPS4_LIGHT_FILE=$PWD/work/light/$n.rgb "$@" > $S/$n.score 2>&1
find ~/.local/share/shadPS4/screenshots -name '*game*' -newer /var/tmp/$n.start | sort > $S/$n.pics; wc -l < $S/$n.pics; tail -2 $S/$n.score | cut -c1-200; python3 -I $S/swing.py work/light/$n.rgb 80 | tail -6
