#!/bin/bash
# anon.sh <name> <from s> <length s> [VAR=VAL...]: a run at 720 lines that records who allocates memory (page faults with call chains)
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; P=$HOME/Progetti/TLOU2-ARM; cd $P; n=$1; a=$2; l=$3; shift 3
(DUR=${DUR:-200} bash $S/play.sh $n "$@" > $S/$n.out 2>&1) & sleep $a
p=$(pgrep -f '^[^ ]*/shadps4 -g ' | head -1); [ -n "$p" ] || exit 1
( for i in $(seq $((l*4))); do echo "$(date +%T.%N | cut -c1-12) $(grep -E 'RssAnon|VmSwap' /proc/$p/status | awk '{printf "%s%d MB ",$1,$2/1024}') avail $(awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo)"; sleep 0.25; done > $S/$n.anon ) &
LD_LIBRARY_PATH=opt/perf/lib opt/perf/perf record -q -e page-faults -c 16 --call-graph fp -o $S/$n.perf -p $p -- sleep $l 2>&1 | tail -2
[ -n "$STOP" ] && bash $S/stop.sh; wait
