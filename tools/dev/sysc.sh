#!/bin/bash
# sysc.sh [seconds]: what the command thread of the running game does in the kernel: faults and switches per second, then its system calls
N=${1:-3}; S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; P=$(pgrep -f '^[^ ]*/shadps4 -g ' | head -1); [ -z "$P" ] && { echo "no game"; exit 1; }
T=$(for t in /proc/$P/task/*; do [ "$(cat $t/comm)" = shadPS4:GpuComm ] && echo "$(awk '{print $14+$15}' $t/stat) $(basename $t)"; done | sort -rn | head -1 | cut -d' ' -f2)
snap() { awk '{print $10,$12,$14,$15}' /proc/$P/task/$T/stat; awk '/ctxt/{print $2}' /proc/$P/task/$T/status; }
a=($(snap)); sleep $N; b=($(snap)); echo "per second: minor faults $(( (b[0]-a[0])/N )) major $(( (b[1]-a[1])/N )) user $(( (b[2]-a[2])/N ))% kernel $(( (b[3]-a[3])/N ))% waits $(( (b[4]-a[4])/N )) preempted $(( (b[5]-a[5])/N ))"
distrobox enter shadps4-dev -- timeout -s INT $N strace -c -p $T </dev/null 2>&1 | head -20
distrobox enter shadps4-dev -- timeout -s INT 1 strace -T -e trace='!clock_gettime' -p $T </dev/null > $S/sysc.txt 2>&1; echo "$(wc -l < $S/sysc.txt) calls in $S/sysc.txt"
