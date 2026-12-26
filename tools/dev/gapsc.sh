#!/bin/bash
# gapsc.sh <name> <film frame> <windows> [VAR=VAL...]: testjackson run; from that film frame on measures windows of 800 submissions, how long the GPU stands still between them
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; cd ~/Progetti/TLOU2-ARM; n=$1; at=$2; w=$3; shift 3; G=/var/tmp/$n.go; rm -f $G /var/tmp/$n.gap work/light/$n.rgb
(for i in $(seq 400); do sleep 1; [ $(($(stat -c %s work/light/$n.rgb 2>/dev/null || echo 0)/43200)) -ge $at ] && break; done; for k in $(seq $w); do touch $G; sleep 4; done; python3 -I $S/gpuwho.py 4 > /var/tmp/$n.who) &
SECS=${SECS:-125} bash $S/scene.sh $n ${TPL:-testjackson.tpl} VK_ADD_LAYER_PATH=$S/gap VK_INSTANCE_LAYERS=VK_LAYER_TLOU2_gap GAP_OUT=/var/tmp/$n.gap GAP_GO=$G "$@" > $S/$n.res 2>&1; wait
python3 -I $S/gapview.py /var/tmp/$n.gap; cat /var/tmp/$n.who
