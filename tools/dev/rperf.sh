#!/bin/bash
# rperf.sh <out file> <seconds>: call graph of the emulator's drawing, decoding and recording threads, inside a run (at.sh)
R=$HOME/Progetti/TLOU2-ARM; p=$(pgrep -f '^[^ ]*/shadps4 -g ' | head -1); T=""
for t in /proc/$p/task/*; do c=$(cat $t/comm 2>/dev/null); case "$c" in *Rendere*|*GpuComm*|*VkRec*|*Tables*) T="$T,${t##*/}"; echo "${t##*/} $c";; esac; done
LD_LIBRARY_PATH=$R/opt/perf/lib $R/opt/perf/perf record -q -m 1024 -e cpu-clock/freq=1499/u -g -t ${T#,} -o $1 -- sleep $2 2>&1 | tail -2; ls -la $1
