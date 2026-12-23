#!/bin/bash
# jobs.sh <pid> <out> [seconds] [thread name]: where the game's threads of that name spend their time (perf, by thread name)
cd ~/Progetti/TLOU2-ARM; T=$(for t in /proc/$1/task/*; do [ "$(cat $t/comm)" = "${4:-NdJobWorkerThre}" ] && basename $t; done | paste -sd,)
LD_LIBRARY_PATH=opt/perf/lib taskset -c 0-2 opt/perf/perf record -F 400 -t $T -o /var/tmp/$2.perf -- sleep ${3:-5} >/dev/null 2>&1
LD_LIBRARY_PATH=opt/perf/lib opt/perf/perf report -i /var/tmp/$2.perf --stdio --no-children 2>/dev/null | grep "%" | head -40 | cut -c1-150 > work/s/$2.jobs
