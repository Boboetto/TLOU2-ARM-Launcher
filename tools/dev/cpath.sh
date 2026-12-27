#!/bin/bash
# cpath.sh <test name> <out name>: 2 s of exact switch records, samples and the emulator's own events (test started with SHADPS4_TIMELINE=$S/tl.go) of the running game
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; cd ~/Progetti/TLOU2-ARM; p=$(pgrep -f '^[^ ]*/shadps4 -g ' | head -1); [ -n "$p" ] || exit 1; export LD_LIBRARY_PATH=$PWD/opt/perf/lib
W=""; for a in $3 $4 $5 $6; do W="$W -e mem:$a/4:w:u"; done
( sleep 0.7; touch $S/tl.go ) &
taskset -c 0-2 opt/perf/perf record -N -k CLOCK_MONOTONIC --switch-events -m 1024 --sample-cpu -g -e "cpu-clock/freq=1499/u" $W -p $p -o /var/tmp/$2.data -- sleep 2 2>&1 | tail -1
wait; sleep 1.5; opt/perf/perf script -i /var/tmp/$2.data --show-switch-events -F comm,tid,cpu,time,event,ip,sym > /var/tmp/$2.scr 2>/dev/null; ls -la /var/tmp/$2.scr
sed 's/\x1b\[[0-9;]*m//g' $(cat $S/$1.log) | grep -a "\[tl" > /var/tmp/$2.tl; grep -c . /var/tmp/$2.tl
