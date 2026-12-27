#!/bin/bash
# rxself.sh [jobs]: the official way from the user's copy to ARM code (recompiler/recompile.sh), here on the console, into a test folder on the SD card; capped like safe-build.sh, Eco above 72 C, stops below 900 MB or 25 % battery; resumes when called again
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; R=${S%/work/s}; J=${1:-4}; O=/run/media/armada/FF4Y7/tlou2-work/rxself; G=/run/media/armada/FF4Y7/Games/CUSA10249
systemctl --user is-active -q tlou2-blackbox || { echo "the recorder is not running"; exit 1; }
pgrep -f '^[^ ]*/shadps4 ' >/dev/null && { echo "a game or a translation runs"; exit 1; }; pgrep -x ninja >/dev/null && { echo "a build runs"; exit 1; }
mkdir -p $O; distrobox enter shadps4-dev -- true </dev/null
systemctl --user set-property --runtime libpod-$(podman inspect -f '{{.Id}}' shadps4-dev).scope MemoryHigh=5G MemoryMax=6G MemorySwapMax=3G
now=balanced; armada-power profile $now; m=0; low=99999; t0=$(date +%s)
distrobox enter shadps4-dev -- nice -n 12 env JOBS=$J bash $R/TLOU2-ARM-Launcher/recompiler/recompile.sh $G $O $O/work </dev/null > $O/out.txt 2> $O/err.txt & p=$!
while kill -0 $p 2>/dev/null; do t=$(cat /sys/class/thermal/thermal_zone*/temp 2>/dev/null | sort -rn | head -1); [ $t -gt $m ] && m=$t; a=$(awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo); [ $a -lt $low ] && low=$a
  bad=; [ $a -lt 900 ] && bad="only $a MB available"; [ "$(cat /sys/class/power_supply/battery/status)" = Discharging ] && [ "$(cat /sys/class/power_supply/battery/capacity)" -le 25 ] && bad="battery"; pgrep -f '^[^ ]*/shadps4 -g ' >/dev/null && bad="a game runs"
  [ -n "$bad" ] && { echo "stopped: $bad"; pkill -INT -x ninja; sleep 5; }
  want=$now; [ $t -gt 72000 ] && want=eco; [ $t -lt 62000 ] && want=balanced; [ $want != $now ] && { armada-power profile $want; now=$want; }; sleep 1; done
wait $p; r=$?; armada-power profile balanced; tail -1 $O/out.txt; echo "code $r, $(( $(date +%s) - t0 )) s, hottest $m, lowest memory $low MB"; ls -la $O $O/libs | cut -c20-120
