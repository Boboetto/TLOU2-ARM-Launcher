#!/bin/bash
# cost.sh <name> <seconds>: heavy scene, then what each 8x8 compute shader of the frame costs (one variant per shader)
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; cd ~/Progetti/TLOU2-ARM; n=$1; secs=$2; : > $S/$n.live
(DUR=$((secs+240)) SECS=$secs bash $S/score.sh $n VK_DRIVER_FILES=$PWD/opt/turnip/icd.json TU_DEBUG=sysmem SHADPS4_COST_LIVE=$S/$n.live > $S/$n.score 2>&1 &)
for i in $(seq 150); do sleep 2; grep -qE "^[0-9]{2}:[0-9]{2}:" $S/$n.score && break; grep -q "ended\|busy" $S/$n.score && exit 1; done
L=$(cat $S/$n.log); sleep 12; echo seen > $S/$n.live; sleep 4
sed 's/\x1b\[[0-9;]*m//g' $L | grep -aoE "\[live\] seen [0-9a-f]+ [0-9]+" | awk '{print $3,$4}' | sort -u > $S/$n.seen
python3 -I $S/cslist.py | grep "^(8, 8, 1)" | tr ' ' '\n' > $S/$n.88
awk 'NR==FNR{a[$1]=1;next} ($1 in a){print "cs="$1" ("$2" dispatches)"}' $S/$n.88 $S/$n.seen > $S/$n.live
wc -l < $S/$n.live; while ! grep -q "hottest\|ended" $S/$n.score; do sleep 3; done; python3 -I $S/cost.py $L 45
