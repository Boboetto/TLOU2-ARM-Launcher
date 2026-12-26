#!/bin/bash
# livesc.sh <name> <list>: Ellie's room; from film frame 4150 on SHADPS4_COST_LIVE works through the list: what each thing really costs in the whole frame
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; cd ~/Progetti/TLOU2-ARM; n=$1; : > $S/$n.live; rm -f work/light/$n.rgb
(for i in $(seq 400); do sleep 1; [ $(($(stat -c %s work/light/$n.rgb 2>/dev/null || echo 0)/43200)) -ge 4150 ] && break; done; cat $2 > $S/$n.live) &
SECS=${SECS:-240} bash $S/scene.sh $n testjackson.tpl SHADPS4_COST_LIVE=$S/$n.live SHADPS4_COST_FRAMES=${FRAMES:-12} $VARS > $S/$n.res 2>&1; wait
python3 -I $S/cost.py $(cat $S/$n.log) 80 | sed -E 's/ps=[0-9a-f]+ //g'
