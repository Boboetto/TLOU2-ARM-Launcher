#!/bin/bash
# watch.sh <name>: waits for the first heavy scene of the running session and profiles its command thread
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/scratch}; cd ~/Progetti/TLOU2-ARM; n=$1
for i in $(seq 1 45); do pgrep -f "^[^ ]*/shadps4 -g " >/dev/null && break; sleep 2; done; sleep 12; L=$(ls -t logs/run-*.out.log | head -1); echo $L > $S/$n.log
while pgrep -f '^[^ ]*/shadps4 -g ' >/dev/null; do
  x=$(tail -c 200000 $L | grep -a "\[stats\]" | tail -1 | grep -aoE "draws [0-9]+" | cut -d' ' -f2); [ "${x:-0}" -gt ${DRAWS:-1200} ] && break; sleep 3; done
cp /proc/$(pgrep -f "^[^ ]*/shadps4 -g " | head -1)/maps $S/$n.maps; date +%T; echo "draws $x"; P=$(pgrep -f "^[^ ]*/shadps4 -g " | head -1); g() { grep -h drm-engine-gpu /proc/$P/fdinfo/* 2>/dev/null | awk '{if($2>m)m=$2}END{print m/1e6}'; }; a=$(g); ta=$(date +%s%N); bash $S/pf.sh $n-pf 15 > $S/$n.pf; b=$(g); tb=$(date +%s%N); echo "$a $b $ta $tb" | awk '{printf "GPU busy %.0f %%\n", ($2-$1)*1e8/($4-$3)}'; armada-power profile | tr '\n' ' '; tail -c 200000 $L | sed -E 's/\x1b\[[0-9;]*m//g' | grep -a "\[stats\]" | tail -1 | cut -c60-1700
grep -aE "missing\]|range\]|Critical" $L | sed -E 's/\x1b\[[0-9;]*m//g' | sort | uniq -c | sort -rn | head -5 | cut -c1-400
