#!/bin/bash
# mv.sh <name> <steps file> [VAR=VAL...]: opens the saved garage scene, then follows the steps (rides) and shows fps, drawing thread and GPU sample by sample, with a sheet of pictures
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; cd ~/Progetti/TLOU2-ARM; n=$1; steps=$2; shift 2; rm -f $S/$n.log $S/$n.score
secs=$(awk '{s+=$2} END{print int(s/1000)+8}' $steps)
(TPL=testgarage.tpl DUR=$((secs+300)) SECS=$secs bash $S/score.sh $n VK_DRIVER_FILES=$PWD/opt/turnip/icd.json TU_DEBUG=sysmem SHADPS4_LOD_SCALE=1.5 SHADPS4_FSR=1 SHADPS4_FULL_DENSITY=1 SHADPS4_AUTO_SCREENSHOT=8 "$@" > $S/$n.score 2>&1; echo "score ended" >> $S/$n.score) &
for i in $(seq 300); do sleep 1; grep -qE "^[0-9]{2}:[0-9]{2}:" $S/$n.score 2>/dev/null && break; grep -q "score ended" $S/$n.score 2>/dev/null && { cat $S/$n.score; exit 1; }; done
sleep 18; touch /var/tmp/$n.t0; cp $steps $S/press.n; mv $S/press.n $S/press; echo "moving from $(date +%T) for $secs s"; wait
sed 's/\x1b\[[0-9;]*m//g' $(cat $S/$n.log) > /var/tmp/$n.txt
[ -s $S/$n.stats ] || grep -a "\[stats\]" /var/tmp/$n.txt | tail -40 > $S/$n.stats
sed -E 's/.*\[stats\] ([0-9.]+) fps.*cpu ([0-9]+) idle ([0-9]+) \| draws ([0-9]+) dispatches ([0-9]+).*gpu ([0-9.]+) Mcycles, ([0-9.]+) ms.*/\1 \2 \3 \4 \5 \6 \7/' $S/$n.stats | grep -E '^[0-9.]+ [0-9]' > $S/$n.st; echo "fps cpu idle draws dispatches Mcycles gpu_ms"; cat $S/$n.st
awk '{f+=$1;c+=$2;g+=$7;m+=$6; if(NR==1||$1<l)l=$1} END{printf "MEAN fps %.1f (lowest %.1f) renderer %.1f gpu %.1f ms %.1f Mc, %d samples\n",f/NR,l,c/NR,g/NR,m/NR,NR}' $S/$n.st
grep -a "\[compile\]" /var/tmp/$n.txt | wc -l; grep -a "\[pipelines\]" /var/tmp/$n.txt | tail -3 | sed 's/.*Report: //'; tail -8 work/frames/$n/heat.txt | cut -c1-200
P=$(find ~/.local/share/shadPS4/screenshots -name '*.png' -newer /var/tmp/$n.t0 | sort | head -15); magick montage $P -tile 4x -geometry 480x270+2+2 $S/$n-m.jpg
