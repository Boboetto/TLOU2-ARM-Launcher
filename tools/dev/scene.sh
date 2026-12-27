#!/bin/bash
# scene.sh <name> <template> [VAR=VAL...]: goes on from a saved game (work/<template>, with <template>.download) without touching anything, films SECS (150) seconds after the menu, 160x90, and counts jumps of light
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; cd ~/Progetti/TLOU2-ARM; n=$1; t=$2; shift 2; touch /var/tmp/$n.start
TPL=$t SOON=1 DUR=$((${SECS:-150}+260)) SECS=${SECS:-150} bash $S/score.sh $n VK_DRIVER_FILES=$PWD/opt/turnip/icd.json TU_DEBUG=sysmem TU_MAP_LOG=/var/tmp/$n.maps SHADPS4_LOD_SCALE=1.5 SHADPS4_FSR=1 SHADPS4_FULL_DENSITY=1 SHADPS4_GAME_HEIGHT=540 SHADPS4_AUTO_SCREENSHOT=${SHOT:-4} SHADPS4_LIGHT_WATCH=${WATCH:-1000} SHADPS4_LIGHT_FILE=$PWD/work/light/$n.rgb "$@" > $S/$n.score 2>&1
sed 's/\x1b\[[0-9;]*m//g' $(cat $S/$n.log) > /var/tmp/$n.txt
find ~/.local/share/shadPS4/screenshots -name '*game*' -newer /var/tmp/$n.start | sort > $S/$n.pics; magick montage $(tail -40 $S/$n.pics) -resize 320x180 -tile 8x -geometry +2+2 $S/$n-p.jpg
tail -4 $S/$n.score | cut -c1-200; $S/dark work/light/$n.rgb | tail -30; grep -a "\[stats\]" /var/tmp/$n.txt | tail -200 | sed -E 's/.*\[stats\] ([0-9.]+) fps.*draws ([0-9]+) .*/\1 \2/' | awk '{f+=$1;n++} END{printf "mean fps %.1f of %d samples\n",f/n,n}'
grep -aE "\[audio\]|\[bias\]|Unknown opcode|<Critical>" /var/tmp/$n.txt | cut -c1-220 | sort | uniq -c | tail -24
