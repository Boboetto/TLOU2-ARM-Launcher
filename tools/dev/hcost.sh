#!/bin/bash
# hcost.sh <name> <file with variants> [VAR=VAL...]: open gate scene; what each line of the file costs or saves on the GPU (see SHADPS4_COST_LIVE), dearest first (env SECS=100, FRAMES=10)
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; cd ~/Progetti/TLOU2-ARM; n=$1; v=$2; shift 2; : > $S/$n.live; rm -f $S/$n.score $S/$n.log
(PROFILE=0 SECS=${SECS:-100} bash $S/heavy.sh $n SHADPS4_COST_LIVE=$S/$n.live SHADPS4_COST_FRAMES=${FRAMES:-10} "$@" > $S/$n.heavy 2>&1) &
for i in $(seq 240); do sleep 1; grep -q "menu passed" $S/$n.score 2>/dev/null && break; done; sleep ${AT:-34}; cp $v $S/$n.live; wait
cat $S/$n.heavy; sed 's/\x1b\[[0-9;]*m//g' $(cat $S/$n.log) | grep -a "per frame:.*barriers" | tail -1 | sed 's/.*per frame/per frame/'; python3 -I $S/cost.py $(cat $S/$n.log) 80
