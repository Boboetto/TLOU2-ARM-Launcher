#!/bin/bash
# hrun.sh <name> [VAR=VAL...]: heavy.sh without profiler, 45 s, and next to it the GPU's clock, heat and limits and the CPU time per thread (env AT=48)
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; cd ~/Progetti/TLOU2-ARM; n=$1; rm -f $S/$n.score $S/$n.temp $S/$n.cores
(for i in $(seq 240); do sleep 1; grep -q "menu passed" $S/$n.score 2>/dev/null && break; done; sleep ${AT:-48}; python3 -I $S/gtherm.py 14 /var/tmp/$n.temp > $S/$n.temp; P=$(pgrep -f '^[^ ]*/shadps4 -g ' | head -1); [ -n "$P" ] && { python3 -I $S/cores.py $P 6 > $S/$n.cores 2>&1; bash $S/jobs.sh $P $n 5; }) > /dev/null 2>&1 &
PROFILE=0 SECS=${SECS:-45} bash $S/heavy.sh "$@" > $S/$n.hout 2>&1; wait
head -1 $S/$n.hout; sed 1d $S/$n.temp | cut -c1-200 | head -8; head -5 $S/$n.cores | cut -c1-160; tail -8 $PWD/work/frames/$n/heat.txt | cut -c1-200
sed 's/\x1b\[[0-9;]*m//g' $(cat $S/$n.log) > /var/tmp/$n.txt; grep -a "\[cpu-cs\]" /var/tmp/$n.txt | sed 's/.*\[cpu-cs\]//' | tail -2; tail -1 /var/tmp/$n.txt | cut -c1-200
