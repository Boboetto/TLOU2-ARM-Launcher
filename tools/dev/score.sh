#!/bin/bash
# score.sh <name> [VAR=VAL...]: drives to the first heavy scene and averages one minute of its statistics
# (no profiler, one picture every 30 s: the notification of each picture has the screen drawn again), then stops.
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; cd ~/Progetti/TLOU2-ARM; n=$1; shift
pgrep -f '^[^ ]*/shadps4 -g ' >/dev/null && { echo busy; exit 1; }
# saved games of its own, the same at every start: "Continua" always leads to the garage of the prologue
tpl=work/${TPL:-testhome.tpl}; [ -d $tpl ] && { rsync -a --delete $tpl/ work/testhome/; rm -rf work/testhome.download; mkdir work/testhome.download; [ -d $tpl.download ] && cp -a $tpl.download/. work/testhome.download/; set -- SHADPS4_HOME_DIR=$PWD/work/testhome SHADPS4_IGNORE_PADS=1 "$@"; }
touch logs/.score-start
export HOT=${HOT:-76000} COOL=${COOL:-70000}
(DUR=${DUR:-420} FROM=30 COUNT=60 setsid bash $S/pro.sh $n ${PRESS:-up:9999} SHADPS4_PRESS_FILE=$S/press SHADPS4_AUTO_SCREENSHOT=30 SHADPS4_GPU_TRAIL=${TRAIL:-0} ${FRAME:+SHADPS4_DUMP_FRAME_DIR=$FRAME} "$@" > $S/$n.sum 2>&1 &)
for i in $(seq 1 45); do pgrep -f "^[^ ]*/shadps4 -g " >/dev/null && break; sleep 2; done; sleep 12
# without this the log of an older run was judged when the start was refused (27 Dec)
pgrep -f "^[^ ]*/shadps4 -g " >/dev/null || [ logs/.score-start -ot "$(ls -t logs/run-*.out.log | head -1)" ] || { echo "THE GAME DID NOT START"; rm -f $S/$n.log; echo /dev/null > $S/$n.log; exit 1; }
L=$(ls -t logs/run-*.out.log | head -1); echo $L > $S/$n.log
# somebody took the controls (safe-run.sh sees it): the game is theirs, nothing here presses or ends anything any more
user() { [ -e "$XDG_RUNTIME_DIR/tlou2-user-plays" ] || grep -aqm1 '\[user\] plays now' $L; }
theirs() { user && { echo "the user plays: test over, the game goes on"; echo "waits: -"; exit; }; }
while pgrep -f '^[^ ]*/shadps4 -g ' >/dev/null; do
  theirs
  if tail -c 20000 $L | grep -aq "WaitRegMem stalled [3-9][0-9]s"; then P=$(pgrep -f '^[^ ]*/shadps4 -g ' | head -1); echo "STUCK: stacks in $S/$n.stacks"
    timeout 60 eu-stack -p $P > $S/$n.stacks 2>/dev/null; bash $S/stop.sh >/dev/null; echo "waits: -"; exit; fi
  x=$(tail -c 200000 $L | grep -a "\[stats\]" | tail -1 | grep -aoE "draws [0-9]+" | cut -d' ' -f2); [ "${x:-0}" -gt 1200 ] && break
  # lost in the menu, or short of memory: stop at once (the credits fill the memory)
  if [ -z "$PRESS" ] && [ -z "$begun" ] && [ "${pressed:-0}" -gt 9 ]; then echo "lost in the menu after $pressed presses, stopped"; bash $S/stop.sh >/dev/null; echo "the game has ended"; echo "waits: -"; exit; fi
  if [ "$(awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo)" -lt 450 ]; then echo "memory low, stopped"; bash $S/stop.sh >/dev/null; echo "the game has ended"; echo "waits: -"; exit; fi
  # the menu draws 150 to 400 things: press cross every 9 s until it has gone (loading draws fewer)
  if [ -z "$PRESS" ] && [ -z "$begun" ]; then
    if [ "${x:-0}" -ge 150 ] && [ "$x" -le 400 ]; then menu=$((menu+1)); away=0; [ $((menu % 4)) = 2 ] && { echo x > $S/press; pressed=$((pressed+1)); }
    elif [ "${pressed:-0}" -ge 4 ] && { away=$((away+1)); [ $away -ge 3 ]; }; then begun=1; echo "menu passed after $pressed presses"; [ -n "$SOON" ] && break; fi; fi
  sleep 2; done
gone() { pgrep -f '^[^ ]*/shadps4 -g ' >/dev/null && [ "$(ls -t logs/run-*.out.log | head -1)" = "$L" ] && return; echo 'the game has ended'; echo 'waits: -'; exit; }
gone; date +%T; sleep 18; from=$(grep -ac "\[stats\]" $L)
if [ -n "$PROF" ]; then P=$(pgrep -f '^[^ ]*/shadps4 -g ' | head -1); cp /proc/$P/maps $S/$n.maps
  T=$(for t in /proc/$P/task/*; do [ "$(cat $t/comm)" = shadPS4:GpuComm ] && echo "$(awk '{print $14+$15}' $t/stat) $(basename $t)"; done | sort -rn | head -1 | cut -d' ' -f2)
  snap() { for t in /proc/$P/task/*; do echo "$(basename $t) $(awk '{print $14,$15}' $t/stat) $(tr ' ' _ < $t/comm)"; done; }
  snap > $S/$n.th0; LD_LIBRARY_PATH=opt/perf/lib taskset -c 0-2 opt/perf/perf record -F 1499 --call-graph fp -t $T -o $S/$n-pf.data -- sleep 10 >/dev/null 2>&1; snap > $S/$n.th1
  LD_LIBRARY_PATH=opt/perf/lib taskset -c 0-2 opt/perf/perf stat -e cycles:u,instructions:u,cache-misses:u,stalled-cycles-backend:u -t $T -- sleep 3 2> $S/$n.pstat; fi
read g0 t0 < <(bash $S/gbusy.sh)
for i in $(seq 1 ${SECS:-60}); do sleep 1; user && break; pgrep -f '^[^ ]*/shadps4 -g ' >/dev/null || break; armada-power profile; done | sort | uniq -c | tr '\n' ' '; echo
read g1 t1 < <(bash $S/gbusy.sh); [ "$t1" -gt "$t0" ] 2>/dev/null && echo "GPU busy $(( (g1-g0)*100/(t1-t0) )) %"
theirs; gone
# FRAME=<empty folder>: records one whole frame there at the end
if [ -n "$FRAME" ]; then touch $FRAME/go; for i in $(seq 1 60); do sleep 2; grep -aq "\[frame\] end" $L && break; done; grep -a "\[frame\] end" $L | tail -1 | cut -c1-120; fi
theirs
bash $S/stop.sh > /dev/null
# bright colours in the right half of the pictures of the garage: garbage (saturation, brightest red and blue, mean)
for f in $(find ~/.local/share/shadPS4/screenshots -name '*.png' -newer $S/$n.log -size +1500k | sort); do bash $S/cmp2/one.sh $f | awk '{split($1,a,"_"); printf "%s:%d/%d/%d/%d%s ", a[2], $2,$4,$5,$6, ($4>200||$5>200)?"=LOOK":""}'; done; echo
sed 's/\x1b\[[0-9;]*m//g' $L | grep -a "\[stats\]" | tail -n +$((from+1)) > $S/$n.stats
python3 -I $S/score.py $S/$n.stats; tail -2 work/frames/$n/heat.txt
grep -aE "Critical|Device lost|SRT walker: load" $L | cut -c1-160 | tail -3
