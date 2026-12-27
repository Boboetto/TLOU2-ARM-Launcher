#!/bin/bash
# towngpc.sh <name> [VAR=VAL...]: main street of Jackson with the GPU's own counters per pass and shader (view: gpcview.py /var/tmp/<name>.gpc 70)
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; n=$1; shift; rm -f /var/tmp/$n.gpc /var/tmp/$n.go
P1=0 P2=0 GO=/var/tmp/$n.go SECS=${SECS:-150} bash $S/town.sh $n VK_ADD_LAYER_PATH=$S/gpc VK_INSTANCE_LAYERS=VK_LAYER_TLOU2_gpc GPC_MODE=${MODE:-pass} GPC_EVERY=${EVERY:-30} GPC_OUT=/var/tmp/$n.gpc GPC_GO=/var/tmp/$n.go SHADPS4_OBJECT_NAMES=1 TU_DEBUG=sysmem,perfc "$@"
python3 -I $S/gpcview.py /var/tmp/$n.gpc ${ROWS:-60} | cut -c1-230
