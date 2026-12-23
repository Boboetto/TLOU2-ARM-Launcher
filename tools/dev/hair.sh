#!/bin/bash
# hair.sh <name> [VAR=VAL...]: opening film up to Ellie's close-up and one whole recorded frame of it in work/frames/<name>-dump, then stops
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; cd ~/Progetti/TLOU2-ARM; n=$1; shift; D=$PWD/work/frames/$n-dump; mkdir -p $D
while pgrep -f '^[^ ]*/shadps4 -g ' >/dev/null; do sleep 1; done
rm -f $S/$n.log; (SECS=200 bash $S/intro.sh $n SHADPS4_DUMP_FRAME_DIR=$D "$@" > $S/$n.iout 2>&1 &)
# only ever stops the game of this run: a helper left waiting once closed the next one
mine() { [ -f $S/$n.log ] && [ "$(ls -t logs/run-*.out.log | head -1)" = "$(cat $S/$n.log)" ] && pgrep -f '^[^ ]*/shadps4 -g ' >/dev/null; }
sleep 50; mine || { echo "the game is not running"; exit 1; }
python3 -I $S/cue2.py work/light/$n.rgb $D/go 220 & c=$!; while kill -0 $c 2>/dev/null; do sleep 1; mine || { kill $c; echo "the game has ended"; exit 1; }; done
L=$(cat $S/$n.log); [ -f $D/go ] || grep -aq "\[frame\] begin" $L || { echo "scene not seen"; exit 1; }
for i in $(seq 1 60); do sleep 1; grep -aq "\[frame\] end" $L && break; done; grep -a "\[frame\] end" $L | tail -1 | cut -c1-200; date +%T; sleep 3; mine && bash $S/stop.sh; ls $D | wc -l; du -sh $D
