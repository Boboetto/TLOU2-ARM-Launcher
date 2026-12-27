#!/bin/bash
# liveab-set.sh <test name> [s per part] [rounds]: waits until the test stands still in the street, then compares the new ways of waiting and calling with the old ones
R=$HOME/Progetti/TLOU2-ARM; S=$R/work/s; n=$1; cd $R
for i in $(seq 150); do grep -q "^lup" $S/$n.stops 2>/dev/null && break; sleep 2; done; sleep 6
OLD=cloth:1,spin_rests:-1,mutex_rests:-1,quick_calls:0,pause_sleep:0
python3 -I $S/liveab.py $n ${2:-9} ${3:-3} "old=$OLD" "locks=cloth:1,quick_calls:0" "all=cloth:1" "all+gpu=cloth:2" | tee $S/$n.ab
