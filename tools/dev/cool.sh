#!/bin/bash
# cool.sh: build in Balanced, in Eco while a core is above 72 C; then back to Balanced; prints the hottest temperature
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; now=balanced; armada-power profile balanced; m=0; bash $S/lb.sh > $S/lb.out 2>&1 & p=$!
while kill -0 $p 2>/dev/null; do t=$(cat /sys/class/thermal/thermal_zone*/temp 2>/dev/null | sort -rn | head -1); [ $t -gt ${m:-0} ] && m=$t
  want=$now; [ $t -gt 72000 ] && want=eco; [ $t -lt 62000 ] && want=balanced; [ $want != $now ] && { armada-power profile $want; now=$want; }; sleep 0.5; done
wait $p; armada-power profile balanced; cat $S/lb.out; echo "build hottest $m"; grep -q "build installed" $S/lb.out
