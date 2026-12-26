#!/bin/bash
# gpcsc.sh <name> <film frame> <seconds> [VAR=VAL...]: testjackson run with the GPU's own counters per pass and shader from that film frame on
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; cd ~/Progetti/TLOU2-ARM; n=$1; at=$2; l=$3; shift 3; G=/var/tmp/$n.go; rm -f $G /var/tmp/$n.gpc work/light/$n.rgb
(for i in $(seq 400); do sleep 1; [ $(($(stat -c %s work/light/$n.rgb 2>/dev/null || echo 0)/43200)) -ge $at ] && break; done; touch $G; sleep $l; rm -f $G) &
SECS=125 bash $S/scene.sh $n testjackson.tpl VK_ADD_LAYER_PATH=$S/gpc VK_INSTANCE_LAYERS=VK_LAYER_TLOU2_gpc GPC_MODE=${MODE:-pass} GPC_EVERY=${EVERY:-30} GPC_OUT=/var/tmp/$n.gpc GPC_GO=$G SHADPS4_OBJECT_NAMES=1 TU_DEBUG=sysmem,perfc "$@" > $S/$n.res 2>&1; wait
python3 -I $S/gpcview.py /var/tmp/$n.gpc ${ROWS:-70}
