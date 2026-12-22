#!/bin/bash
# flick.sh <name> [VAR=VAL...]: menu run; tells whether the fog flickers (pictures 1 s apart) and records one frame
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/scratch}; cd ~/Progetti/TLOU2-ARM; n=$1; shift
pgrep -f '^[^ ]*/shadps4 -g ' >/dev/null && { echo busy; exit 1; }
(DUR=${DUR:-100} setsid bash $S/play.sh $n SHADPS4_NATIVE_MODULE=$PWD/opt/rx/librx_game.so SHADPS4_NATIVE_HOT= SHADPS4_AUTO_SCREENSHOT=1 SHADPS4_DUMP_FROM=${FROM:-0} "$@" > $S/$n.out 2>&1 &)
sleep 10; while ! find ~/.local/share/shadPS4/screenshots -name '*.png' -newer $S/$n.start | grep -q .; do sleep 2; done; sleep ${AT:-50}
F=$(find ~/.local/share/shadPS4/screenshots -name '*.png' -newer $S/$n.start | sort | tail -10 | head -9)
v=$(for f in $F; do magick $f -crop 100%x45%+0+0 -resize 64x36! -format '%[fx:int(1000*mean)]\n' info:; done); echo $v
r=$(echo "$v" | sort -n | sed -n '1p;$p' | tr '\n' ' '); set -- $r; [ $(($2-$1)) -gt 40 ] && s=FLICKER || s=steady; echo "$n $s $r"
[ "${REC:-1}" = 1 ] && { touch work/frames/$n/go; for i in $(seq 1 30); do sleep 1; [ -e work/frames/$n/go ] || break; done; sleep 12; ls work/frames/$n | wc -l; du -sh work/frames/$n | cut -f1; }
[ "$s" = steady ] && [ -n "$STOP" ] && bash $S/stop.sh > /dev/null 2>&1
L=$(ls -t logs/run-*.out.log | head -1); sed -E 's/\x1b\[[0-9;]*m//g' $L | grep "stats\]" | tail -1 | sed -E 's/.*OnFrame: //' | cut -c1-90; sed -E 's/\x1b\[[0-9;]*m//g' $L | grep "stats\]" | tail -1 | grep -oE "sync x.*"
