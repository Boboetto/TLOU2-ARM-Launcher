#!/bin/bash
# meas.sh <name> [VAR=VAL...]: sess.sh, then the statistics of the heavy scene and the inclusive profile of the command thread
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/scratch}; cd ~/Progetti/TLOU2-ARM; n=$1; shift
(setsid bash $S/sess.sh $n 900 "$@" > $S/$n.sum 2>&1 &)
for i in $(seq 1 110); do sleep 4; grep -q "stats\]" $S/$n.sum && break; pgrep -f "sess.sh $n" > /dev/null || break; done
sleep 1; cut -c1-2200 $S/$n.sum | sed 's/(skipped 0.0) //g'; tail -1 $(sed 's/.out.log/.mem.log/' $S/$n.log) | cut -c1-150
python3 -I $S/incl.py $S/$n.maps $S/$n-pf.data ${TOP:-45}
