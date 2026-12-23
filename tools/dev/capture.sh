#!/bin/bash
# capture.sh <name> <hash> [hash...]: open gate scene; saves the next NUM (2) dispatches of each compute shader into work/frames/<name>-cap (for cap/cap). VARS="A=1 B=2" for the game.
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; cd ~/Progetti/TLOU2-ARM; n=$1; shift; D=$PWD/work/frames/$n-cap; [ -e $D ] && { echo "$D is there already"; exit 1; }; mkdir -p $D; rm -f $S/$n.score $S/$n.log
(PROFILE=0 SECS=${SECS:-45} bash $S/heavy.sh $n SHADPS4_CAPTURE=$D $VARS > $S/$n.heavy 2>&1) &
for i in $(seq 240); do sleep 1; grep -q "menu passed" $S/$n.score 2>/dev/null && break; grep -q "score ended" $S/$n.score 2>/dev/null && break; done; sleep ${AT:-54}
for h in "$@"; do echo "$h ${NUM:-2}" >> $D/list; done; mv $D/list $D/want; wait
cat $S/$n.heavy | tail -2; sed 's/\x1b\[[0-9;]*m//g' $(cat $S/$n.log) | grep -a "\[capture\]" | sed 's/.*\[capture\]/ /'; ls -la $D | awk '{print $5,$9}'; echo "$n ended $(date +%T)"
