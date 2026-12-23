#!/bin/bash
# qs.sh <tries> [VAR=VAL...]: starts the game again and again until the rare crash at the start; each try ends at the first statistics line with frames
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; cd ~/Progetti/TLOU2-ARM; N=$1; shift
for i in $(seq $N); do
  pgrep -f '^[^ ]*/shadps4 -g ' >/dev/null && { echo busy; exit 1; }
  touch $S/qs.mark; (setsid bash $S/t.sh qs$i 60 700 SHADPS4_FRAME_STATS=1 SHADPS4_CRASH_TABLE=3b619c8,6c80,12,1cd0,1cc8,3b1ad98 "$@" > $S/qs.t 2>&1 &)
  for k in $(seq 50); do pgrep -f '^[^ ]*/shadps4 -g ' >/dev/null && break; sleep 2; done; L=
  for k in $(seq 45); do sleep 1; L=$(find logs -name 'run-*.out.log' -newer $S/qs.mark | sort | tail -1); [ -n "$L" ] || continue
    [ "$(tr -d '\0' < $L | grep -ac '\[stats\]')" -ge 2 ] && break; pgrep -f '^[^ ]*/shadps4 -g ' >/dev/null || break; done
  if grep -aq "heap row" $L; then echo "try $i $(date +%T) CRASH $L"; exit 0; fi
  echo "try $i $(date +%T) fine"; bash $S/stop.sh >/dev/null 2>&1; sleep 2
done; echo "no crash"
