#!/bin/bash
# film3.sh <name> [VAR=VAL...]: the whole opening film, then the first playable scene. Records one whole frame when picture REC of the reference film REF comes (work/frames/<name>-dump), tells the stops of the picture, and plays the steps of the file STEPS (see SHADPS4_PRESS_FILE) once picture GAME comes
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; cd ~/Progetti/TLOU2-ARM; n=$1; shift; D=$PWD/work/frames/$n-dump; mkdir -p $D; F=work/light/$n.rgb; REF=${REF:-work/light/fi2.rgb}
while pgrep -f '^[^ ]*/shadps4 -g ' >/dev/null; do sleep 1; done
rm -f $S/$n.log $F; (SECS=${SECS:-300} bash $S/intro.sh $n SHADPS4_NATIVE_MODULE=$PWD/opt/rx/test/librx_catch.so SHADPS4_TIME_LOG=1 ${REC:+SHADPS4_DUMP_FRAME_DIR=$D} "$@" > $S/$n.iout 2>&1 &)
mine() { [ -f $S/$n.log ] && [ "$(ls -t logs/run-*.out.log | head -1)" = "$(cat $S/$n.log)" ] && pgrep -f '^[^ ]*/shadps4 -g ' >/dev/null; }
for i in $(seq 75); do sleep 2; mine && break; done; mine || { echo "the game is not running"; exit 1; }
(timeout 480 python3 -I $S/stall.py $F /var/tmp/$n 440 > $S/$n.stalls 2>&1 &)
seen() { python3 -I $S/cue3.py $F $REF $1 $2 ${3:-9} & c=$!; while kill -0 $c 2>/dev/null; do sleep 0.3; mine || { kill $c; echo "the game has ended"; exit 1; }; done; wait $c; }
if [ -n "$REC" ]; then seen $REC 400 $NEAR && { date +"recording %T"; touch $D/go; L=$(cat $S/$n.log); for i in $(seq 60); do sleep 1; grep -aq "\[frame\] end" $L && break; done; date +"recorded %T"; du -sh $D; }; fi
if [ -n "$STEPS" ]; then seen ${GAME:-6030,6165,6300} 400 && { sleep ${LEAD:-6}; date +"playing %T"; cp $STEPS $S/press; sleep $(awk '{t+=($2?$2:500)/1000} END{print int(t)+4}' $STEPS); date +"played %T"; }
  mine && bash $S/stop.sh; fi
while mine; do sleep 1; done; pkill -f "$S/stall.py $F"; pkill -f "$S/(score|intro).sh $n "; date +"$n ended %T"
