#!/bin/bash
# capsc.sh <name> <film frame> <hash>...: testjackson run; from that film frame on saves the next NUM (2) dispatches of each compute shader into work/frames/<name>-cap (for cap/cap)
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; cd ~/Progetti/TLOU2-ARM; n=$1; at=$2; shift 2; D=$PWD/work/frames/$n-cap; [ -e $D ] && { echo "$D is there already"; exit 1; }; mkdir -p $D; rm -f work/light/$n.rgb
(for i in $(seq 400); do sleep 1; [ $(($(stat -c %s work/light/$n.rgb 2>/dev/null || echo 0)/43200)) -ge $at ] && break; done; for h in "$@"; do echo "$h ${NUM:-2}" >> $D/list; done; mv $D/list $D/want) &
SECS=${SECS:-125} bash $S/scene.sh $n testjackson.tpl SHADPS4_CAPTURE=$D $VARS > $S/$n.res 2>&1; wait
sed 's/\x1b\[[0-9;]*m//g' $(cat $S/$n.log) | grep -a "\[capture\]" | sed 's/.*\[capture\]/ /'; ls -la $D | awk '{print $5,$9}'
