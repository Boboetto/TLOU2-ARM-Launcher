#!/bin/bash
# onoff.sh <name> <VAR=off value> <VAR=on value> [mode]: Ellie's room twice with the GPU's counters per draw (or mode pass), first with the change off, then on
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}
for k in 0 1; do [ -e $XDG_RUNTIME_DIR/tlou2-user-plays ] && exit; [ $k = 0 ] && v=$2 || v=$3; MODE=${4:-draw} ROWS=3 bash $S/gpcsc.sh $1$k 3950 20 GPC_SIZES=$HOME/Progetti/TLOU2-ARM/opt/turnip/libvulkan_freedreno.so $v; sleep 45; done
python3 -I $S/dkinds.py /var/tmp/${1}0.gpc /var/tmp/${1}1.gpc
