#!/bin/bash
# flk.sh <file>: for each line "<name> [VAR=VAL...]" one run up to the heavy scene, then the share of frames whose light goes out
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/scratch}; cd ~/Progetti/TLOU2-ARM
while read -r n rest; do [ -z "$n" ] && continue
  while systemctl --user list-units "tlou2-*" --state=active,activating --no-legend --plain | grep -q "tlou2-\(test\|game\)"; do sleep 2; done
  SECS=${SECS:-2} bash $S/score.sh $n SHADPS4_LIGHT_WATCH=25 $rest > $S/$n.score 2>&1 < /dev/null
  echo "$n $rest: $(python3 -I $S/light.py $(cat $S/$n.log))" >> $S/flk.res
done < $1; echo "ALL DONE" >> $S/flk.res
