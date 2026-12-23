#!/bin/bash
# heat.sh <seconds>: target 75 C; the user accepts a few minutes around 78 C (2026-12-22). Eco while the game loads and closes, Balanced in between,
# to Eco at 72 C, back below 63 C. At 79 C the game is paused (SIGSTOP) until 70 C: the hottest core
# rises 10 C within a second, faster than lower clocks can stop it.
max=0; now=eco; paused=; pauses=0; armada-power profile eco; SECONDS=0
game() { pgrep -f '^[^ ]*/shadps4 -g ' | head -1; }
trap '[ -n "$paused" ] && kill -CONT $paused; armada-power profile balanced; echo "hottest $max $zone; pauses $pauses"; exit' EXIT INT TERM
types=(); files=(); for z in /sys/class/thermal/thermal_zone*; do [ -r $z/temp ] && cat $z/temp >/dev/null 2>&1 && { files+=($z/temp); types+=("$(<$z/type)"); }; done
while [ $SECONDS -lt $1 ]; do
  t=0; for i in ${!files[@]}; do v=0; read v < ${files[$i]} 2>/dev/null; [ "${v:-0}" -gt $t ] && { t=$v; k=$i; }; done
  [ $t -gt $max ] && { max=$t; zone="${types[$k]} at $(date +%T)"; }
  if [ -z "$paused" ] && [ $t -ge 79000 ]; then paused=$(game); [ -n "$paused" ] && { kill -STOP $paused; pauses=$((pauses+1)); }
  elif [ -n "$paused" ] && [ $t -lt 70000 ]; then kill -CONT $paused; paused=; fi
  want=$now; [ $t -ge ${HOT:-72000} ] && want=eco
  [ $now = eco ] && [ $t -lt ${COOL:-63000} ] && want=balanced
  { [ $SECONDS -lt 55 ] || [ $SECONDS -gt $(( $1 - 20 )) ]; } && want=eco
  [ $want != $now ] && { armada-power profile $want; now=$want; echo "$(date +%T) $t ${types[$k]}: $want"; }
  sleep 0.05
done
