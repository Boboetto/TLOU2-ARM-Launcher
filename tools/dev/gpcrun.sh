#!/bin/bash
# gpcrun.sh <name> [VAR=VAL...]: open gate scene; plain statistics first, then the GPU's own counters per pass and shader (layer in gpc/) into /var/tmp/<name>.gpc (env MODE=pass|cmdbuf, AT=54, FOR=30, EVERY=30)
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; cd ~/Progetti/TLOU2-ARM; n=$1; shift; G=/var/tmp/$n.go; rm -f $G /var/tmp/$n.gpc $S/$n.score $S/$n.log
(PROFILE=0 SECS=${SECS:-68} bash $S/heavy.sh $n TU_DEBUG=${TU:-sysmem},perfc VK_ADD_LAYER_PATH=$S/gpc VK_INSTANCE_LAYERS=VK_LAYER_TLOU2_gpc GPC_MODE=${MODE:-pass} GPC_EVERY=${EVERY:-30} GPC_OUT=/var/tmp/$n.gpc GPC_GO=$G SHADPS4_OBJECT_NAMES=1 "$@" > $S/$n.heavy 2>&1) &
for i in $(seq 240); do sleep 1; grep -q "menu passed" $S/$n.score 2>/dev/null && break; done; sleep ${AT:-54}
st() { sed 's/\x1b\[[0-9;]*m//g' $(cat $S/$n.log) | grep -a "\[stats\]"; }
a=$(st | wc -l); touch $G; sleep ${FOR:-30}; b=$(st | wc -l); rm -f $G; wait
avg() { sed -E 's/.*\[stats\] ([0-9.]+) fps.*cpu ([0-9]+) idle ([0-9]+) \| draws ([0-9]+) dispatches ([0-9]+).*gpu ([0-9.]+) Mcycles, ([0-9.]+) ms.*/\1 \2 \3 \4 \5 \6 \7/' | grep -E '^[0-9. ]+$' | awk '$4>2600{for(i=1;i<=7;i++)s[i]+=$i;n++}END{split("fps cpu idle draws dispatches Mcycles gpu_ms",N," ");for(i=1;i<=7;i++)printf "%s %.1f | ",N[i],s[i]/(n?n:1);print n" samples"}'; }
echo "plain:    $(st | head -$a | tail -8 | avg)"; echo "counting: $(st | head -$b | tail -n +$((a+2)) | avg)"
python3 -I $S/gpcview.py /var/tmp/$n.gpc ${ROWS:-60}
