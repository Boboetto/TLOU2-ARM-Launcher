#!/bin/bash
# multi.sh <file>: one score.sh run per line "<name> [VAR=VAL...]", one after the other
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/scratch}
while read -r n rest; do [ -z "$n" ] && continue
  while systemctl --user list-units "tlou2-*" --state=active,activating --no-legend --plain | grep -q "tlou2-\(test\|game\)"; do sleep 3; done
  tail -3 $S/multi.res 2>/dev/null | grep -q "fps: *pic: *$\|:  *pic: *$" && sleep 45
  SECS=${SECS:-50} bash $S/score.sh $n $rest > $S/$n.score 2>&1 < /dev/null
  echo "$n $rest: $(grep -E '^GPU busy' $S/$n.score) $(grep -E '^fps' $S/$n.score | cut -c1-110) pic: $(grep -E '^[0-9]{6}:' $S/$n.score)" >> $S/multi.res
done < $1; echo "ALL DONE" >> $S/multi.res
