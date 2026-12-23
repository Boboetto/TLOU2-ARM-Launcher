#!/bin/bash
# sysc.sh [seconds]: system calls of the command thread (count and time each)
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/scratch}
P=$(pgrep -f '^[^ ]*/shadps4 -g ' | head -1); best=0
for t in /proc/$P/task/*; do
  [ "$(cat $t/comm)" = "shadPS4:GpuComm" ] || continue
  u=$(awk '{print $14}' $t/stat); [ $u -ge $best ] && { best=$u; T=${t##*/}; }
done
echo "thread $T"
awk '{print "minflt",$10,"stime",$15}' /proc/$P/task/$T/stat
timeout -s INT ${1:-4} $S/strace/usr/bin/strace -c -p $T -o $S/sysc.out; head -22 $S/sysc.out
awk '{print "minflt",$10,"stime",$15}' /proc/$P/task/$T/stat
