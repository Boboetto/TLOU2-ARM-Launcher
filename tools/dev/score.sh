#!/bin/bash
# score.sh <name> [VAR=VAL...]: drives to the first heavy scene and averages one minute of its statistics
# (no profiler, one picture every 30 s: the notification of each picture has the screen drawn again), then stops.
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/scratch}; cd ~/Progetti/TLOU2-ARM; n=$1; shift
pgrep -f '^[^ ]*/shadps4 -g ' >/dev/null && { echo busy; exit 1; }
export HOT=${HOT:-76000} COOL=${COOL:-70000}
(DUR=420 FROM=30 COUNT=60 setsid bash $S/pro.sh $n ${PRESS:-cross:75,cross:83,cross:92,cross:101} SHADPS4_AUTO_SCREENSHOT=30 SHADPS4_GPU_TRAIL=1 "$@" > $S/$n.sum 2>&1 &)
for i in $(seq 1 45); do pgrep -f "^[^ ]*/shadps4 -g " >/dev/null && break; sleep 2; done; sleep 12
L=$(ls -t logs/run-*.out.log | head -1); echo $L > $S/$n.log
while pgrep -f '^[^ ]*/shadps4 -g ' >/dev/null; do
  x=$(tail -c 200000 $L | grep -a "\[stats\]" | tail -1 | grep -aoE "draws [0-9]+" | cut -d' ' -f2); [ "${x:-0}" -gt 1200 ] && break; sleep 2; done
gone() { pgrep -f '^[^ ]*/shadps4 -g ' >/dev/null && [ "$(ls -t logs/run-*.out.log | head -1)" = "$L" ] && return; echo 'the game has ended'; echo 'waits: -'; exit; }
gone; date +%T; sleep 18; from=$(grep -ac "\[stats\]" $L)
if [ -n "$PROF" ]; then P=$(pgrep -f '^[^ ]*/shadps4 -g ' | head -1); cp /proc/$P/maps $S/$n.maps
  T=$(for t in /proc/$P/task/*; do [ "$(cat $t/comm)" = shadPS4:GpuComm ] && echo "$(awk '{print $14+$15}' $t/stat) $(basename $t)"; done | sort -rn | head -1 | cut -d' ' -f2)
  snap() { for t in /proc/$P/task/*; do echo "$(basename $t) $(awk '{print $14,$15}' $t/stat) $(tr ' ' _ < $t/comm)"; done; }
  snap > $S/$n.th0; LD_LIBRARY_PATH=opt/perf/lib taskset -c 0-2 opt/perf/perf record -F 1499 --call-graph fp -t $T -o $S/$n-pf.data -- sleep 10 >/dev/null 2>&1; snap > $S/$n.th1
  LD_LIBRARY_PATH=opt/perf/lib taskset -c 0-2 opt/perf/perf stat -e cycles:u,instructions:u,cache-misses:u,stalled-cycles-backend:u -t $T -- sleep 3 2> $S/$n.pstat; fi
read g0 t0 < <(bash $S/gbusy.sh)
for i in $(seq 1 ${SECS:-60}); do sleep 1; armada-power profile; done | sort | uniq -c | tr '\n' ' '; echo
read g1 t1 < <(bash $S/gbusy.sh); [ "$t1" -gt "$t0" ] 2>/dev/null && echo "GPU busy $(( (g1-g0)*100/(t1-t0) )) %"
gone; bash $S/stop.sh > /dev/null
sed 's/\x1b\[[0-9;]*m//g' $L | grep -a "\[stats\]" | tail -n +$((from+1)) > $S/$n.stats
python3 -I $S/score.py $S/$n.stats; tail -2 work/frames/$n/heat.txt
grep -aE "Critical|Device lost|SRT walker: load" $L | cut -c1-160 | tail -3
