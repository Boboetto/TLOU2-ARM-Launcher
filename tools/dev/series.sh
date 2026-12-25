#!/bin/bash
# series.sh <list>: runs scene.sh one after the other, 45 s apart; each line of the list: name template seconds [VAR=VAL...]; prints the strong single-frame jumps (15 or more of 144 blocks) of each. Stops when the user plays.
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; cd ~/Progetti/TLOU2-ARM
hangs=$(dmesg 2>/dev/null | grep -ci "hangcheck\|gpu recover\|lockup")
while read -r n t secs rest <&9; do [ -z "$n" ] && continue
 [ -e $XDG_RUNTIME_DIR/tlou2-user-plays ] && { echo "the user plays, series over"; break; }
 pgrep -f '^[^ ]*/shadps4 -g ' >/dev/null && { echo "a game runs, series over"; break; }; pgrep -x ninja >/dev/null && { echo "a build runs, series over"; break; }
 [ "$(dmesg 2>/dev/null | grep -ci 'hangcheck\|gpu recover\|lockup')" -gt "$hangs" ] && { echo "the GPU was reset, series over"; break; }
 SECS=$secs bash $S/scene.sh $n $t $rest > $S/$n.res 2>&1
 $S/dark work/light/$n.rgb x | tail -1 | tr ' ' '\n' | awk -F: -v n="$n" -v r="$rest" '$2==1000{b++;next} $2>=15{k++;l=l" "$1":"$2} END{printf "%s [%s]: %d strong jumps, %d black:%s\n",n,r,k,b,l}'
 grep -aE "mean fps|Critical|frames, black" $S/$n.res | cut -c1-190
 sleep 45; done 9< $1
