#!/bin/bash
# ab.sh <list>: runs of a list one after the other, 45 s apart. A line: <name> <template> <seconds> [VAR=VAL...]; in the value of SHADPS4_LEAVE_OUT a comma stands for a blank
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; first=1
while read -r n t s rest; do [ -n "$n" ] || continue
 [ $first = 1 ] || sleep 45; first=0; vars=()
 for w in $rest; do case $w in SHADPS4_LEAVE_OUT=*) v=${w#*=}; vars+=("SHADPS4_LEAVE_OUT=${v//,/ }");; *) vars+=("$w");; esac; done
 SECS=$s bash $S/scene.sh $n $t "${vars[@]}" > $S/$n.res 2>&1 </dev/null; echo "$n done $(date +%T): $(grep "mean fps" $S/$n.res)"
done < "$1"
