#!/bin/bash
# pf.sh <name> <seconds>: samples the busiest command thread of the running game
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/scratch}; cd ~/Progetti/TLOU2-ARM; p=$(pgrep -f '^[^ ]*/shadps4 -g ' | head -1); [ -n "$p" ] || exit 1
cpu() { for x in /proc/$p/task/*; do [ "$(cat $x/comm 2>/dev/null)" = "shadPS4:GpuComm" ] && echo "${x##*/} $(awk '{print $14+$15}' $x/stat)"; done; }
a=$(cpu); sleep 2; b=$(cpu); t=$(join <(echo "$a"|sort) <(echo "$b"|sort) | awk '{print $3-$2,$1}' | sort -rn | head -1 | awk '{print $2}')
LD_LIBRARY_PATH=opt/perf/lib taskset -c 0-2 opt/perf/perf record -F 499 --call-graph fp -t $t -o $S/$1.data -- sleep $2 > /dev/null 2>&1
LD_LIBRARY_PATH=opt/perf/lib taskset -c 0-2 opt/perf/perf report -i $S/$1.data --no-children -g none --percent-limit 0.7 --stdio 2>/dev/null | grep -v "^#" | grep -v "^$" | cut -c1-170 | head -70
