#!/bin/bash
# gpcmv.sh <name> <steps file> <seconds after the start of the ride> <seconds to count> [VAR=VAL...]: mv.sh with the GPU's own counters per pass and shader during a part of the ride
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; n=$1; steps=$2; at=$3; for_=$4; shift 4; G=/var/tmp/$n.go; rm -f $G /var/tmp/$n.gpc
(for i in $(seq 400); do sleep 1; grep -q "^moving" $S/$n.mvout 2>/dev/null && break; done; sleep $at; touch $G; sleep $for_; rm -f $G) &
rm -f $S/$n.mvout
bash $S/mv.sh $n $steps TU_DEBUG=sysmem,perfc VK_ADD_LAYER_PATH=$S/gpc VK_INSTANCE_LAYERS=VK_LAYER_TLOU2_gpc GPC_MODE=${MODE:-pass} GPC_EVERY=${EVERY:-30} GPC_OUT=/var/tmp/$n.gpc GPC_GO=$G SHADPS4_OBJECT_NAMES=1 "$@" > $S/$n.mvout 2>&1
wait; cat $S/$n.mvout; python3 -I $S/gpcview.py /var/tmp/$n.gpc ${ROWS:-70}
