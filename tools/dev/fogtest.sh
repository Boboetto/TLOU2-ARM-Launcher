#!/bin/bash
# fogtest.sh <starts>: builds, then starts the menu several times with a film of every frame; the fog must never swing
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; cd ~/Progetti/TLOU2-ARM
while pgrep -f '^[^ ]*/shadps4 -g ' >/dev/null; do sleep 2; done; sleep 5
if [ -z "$NOBUILD" ]; then bash $S/cool.sh > $S/cool.out 2>&1; grep "^build" $S/cool.out | cut -c1-100; grep -q "build installed" $S/cool.out || { grep -a "error:" -A4 $S/build-rp6.log | cut -c1-200 | head; exit 1; }; fi
for k in $(seq $1); do sleep 25; n=fog$k-$(date +%H%M)
  DUR=${DUR:-62} bash $S/play.sh $n VK_DRIVER_FILES=$PWD/opt/turnip/icd.json TU_DEBUG=sysmem SHADPS4_NATIVE_MODULE=$PWD/opt/rx/librx_game.so SHADPS4_NATIVE_HOT= SHADPS4_LIGHT_WATCH=25 SHADPS4_LIGHT_FILE=$PWD/work/light/$n.rgb SHADPS4_AUTO_PRESS=cross:36 > $S/$n.o 2>&1 < /dev/null
  while pgrep -f '^[^ ]*/shadps4 -g ' >/dev/null; do sleep 1; done
  L=$(ls -t logs/run-*.out.log | head -1); echo "$n $L"; python3 -I $S/swing.py work/light/$n.rgb 80 | tail -1; sed 's/\x1b\[[0-9;]*m//g' $L | grep -a "\[overlap\]" | sed 's/.*\[overlap\]//' | cut -c1-200 | head -12; done
journalctl -k --since "12 min ago" --no-pager | grep -c "hangcheck recover"
