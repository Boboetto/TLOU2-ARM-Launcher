#!/bin/bash
# miss.sh <tries> [VAR=VAL...]: starts the game again and again until commands are missing or it crashes; each try ends in the menu
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; cd ~/Progetti/TLOU2-ARM; N=$1; shift
for i in $(seq $N); do
  pgrep -f '^[^ ]*/shadps4 -g ' >/dev/null && { echo busy; exit 1; }
  touch $S/miss.mark; (setsid bash $S/t.sh miss$i 60 700 SHADPS4_FRAME_STATS=1 "$@" > $S/miss.t 2>&1 &)
  for k in $(seq 50); do pgrep -f '^[^ ]*/shadps4 -g ' >/dev/null && break; sleep 2; done; L=
  for k in $(seq 80); do sleep 1; L=$(find logs -name 'run-*.out.log' -newer $S/miss.mark | sort | tail -1); [ -n "$L" ] || continue
    grep -aq "\[missing\] after\|heap row\|INDEX MIS\|CURSOR SH\|GIVEN TW" $L && break
    [ "$(tr -d '\0' < $L | grep -ac '\[stats\]')" -ge ${LINES_WANTED:-9} ] && break; pgrep -f '^[^ ]*/shadps4 -g ' >/dev/null || break; done
  if grep -aq "\[missing\]\|heap row\|INDEX MIS\|CURSOR SH\|GIVEN TW" $L; then echo "try $i $(date +%T) FOUND $L"; sleep 4; bash $S/stop.sh >/dev/null 2>&1; [ -n "$ALL" ] || exit 0
  else echo "try $i $(date +%T) fine, $(tr -d '\0' < $L | grep -ac '\[stats\]') lines $(sed 's/\x1b\[[0-9;]*m//g' $L | grep -a '\[placement\]' | tail -1 | grep -oE 'frame.*')"; bash $S/stop.sh >/dev/null 2>&1; fi; sleep 3
done; echo "done"
