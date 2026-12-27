#!/bin/bash
# cool.sh: build in BASE (default eco: gentle, after the crash of 25 Dec 01:53), in Eco while a core is above 72 C; stops the build when less than 900 MB are available; then back to Balanced; prints the hottest temperature
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; B=${BASE:-eco}; now=$B; m=0; low=99999
systemctl --user is-active -q tlou2-blackbox || { echo "BUILD FAILED: the recorder is not running"; exit 1; }
bat() { [ "$(cat /sys/class/power_supply/battery/status)" = Discharging ] && [ "$(cat /sys/class/power_supply/battery/capacity)" -le 25 ]; }
bat && { echo "BUILD FAILED: no charger, battery at 25 % or less"; exit 1; }
armada-power profile $B
export JOBS_SAFE=${JOBS_SAFE:-2} BOX_MEM_HIGH=${BOX_MEM_HIGH:-4G} BOX_MEM_MAX=${BOX_MEM_MAX:-5G}
bash $S/lb.sh > $S/lb.out 2>&1 & p=$!
while kill -0 $p 2>/dev/null; do t=$(cat /sys/class/thermal/thermal_zone*/temp 2>/dev/null | sort -rn | head -1); [ $t -gt ${m:-0} ] && m=$t
  a=$(awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo); [ $a -lt $low ] && low=$a; [ $a -lt 900 ] && { echo "stopped: only $a MB available"; pkill -INT -x ninja; sleep 5; }
  bat && { echo "stopped: no charger, battery at 25 % or less"; pkill -INT -x ninja; sleep 5; }
  want=$now; [ $t -gt 72000 ] && want=eco; [ $t -lt 62000 ] && want=$B; [ $want != $now ] && { armada-power profile $want; now=$want; }; sleep 0.5; done
wait $p; armada-power profile balanced; cat $S/lb.out; echo "build hottest $m, lowest memory $low MB"; grep -q "build installed" $S/lb.out
