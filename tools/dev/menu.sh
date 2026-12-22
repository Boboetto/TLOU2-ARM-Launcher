#!/bin/bash
# menu.sh <name> [VAR=VAL...]: 100 s in the main menu, no recording; prints the steady fps and frame costs (Balanced from second 55)
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/scratch}; cd ~/Progetti/TLOU2-ARM; n=$1; shift
pgrep -f '^[^ ]*/shadps4 -g ' >/dev/null && { echo busy; exit 1; }
DUR=${DUR:-100} bash $S/play.sh $n SHADPS4_AUTO_SCREENSHOT=20 "$@" > $S/$n.out 2>&1
R=work/frames/$n/run.txt; grep -a '\[stats\]' $R | sed -E 's/.*OnFrame: //; s/\| buf.*//' | cut -c1-110 | tail -9
grep -a '\[gpu\]' $R | grep "frames, ms" | tail -2 | sed -E 's/.*\[gpu\]//'; grep -aiE "guest_cpu:|Translated library|assert|Unreachable" $R | sort | uniq -c | sort -rn | head -5 | cut -c1-200
