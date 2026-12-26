#!/bin/bash
# oncharge.sh <list>: waits until the console charges (at most 9 hours), then runs the series; between the runs it stops again below 25 % when the charger is gone.
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; cd ~/Progetti/TLOU2-ARM
charges() { [ "$(cat /sys/class/power_supply/qcom-battmgr-usb/online)" = 1 ]; }
for i in $(seq 1080); do charges && [ "$(cat /sys/class/power_supply/battery/capacity)" -ge 30 ] && break; sleep 30; done
charges || { echo "no charger in 9 hours"; exit 1; }
echo "charging since $(date +%T)"; sleep 60
n=0; while read -r line <&8; do [ -z "$line" ] && continue; n=$((n+1))
 c=$(cat /sys/class/power_supply/*/capacity | head -1); charges || [ "$c" -ge 30 ] || { echo "charger gone, battery $c, stopped before run $n"; break; }
 echo "$line" > $S/oncharge.one; bash $S/series.sh $S/oncharge.one 2>&1 | cut -c1-220; done 8< $1
