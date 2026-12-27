#!/bin/bash
# libab.sh <name> <game library> <s per part> <rounds> <liveab settings...>: the street with this library of the game, settings compared in turns, then ends the game
R=$HOME/Progetti/TLOU2-ARM; S=$R/work/s; cd $R; n=$1; so=$2; s=$3; r=$4; shift 4; X=(); [ -n "$LIGHT" ] && X=("SHADPS4_LEAVE_OUT=shadows cs=5232956ba8172b41 cs=5232956bc8256b0b cs=5232956b2db52d22") # LIGHT=1: without the dearest shadows and reflections
[ -e $XDG_RUNTIME_DIR/tlou2-user-plays ] && exit; until ! pgrep -f '^[^ ]*/shadps4 -g ' >/dev/null; do sleep 2; done; sleep 50
[ -e $XDG_RUNTIME_DIR/tlou2-user-plays ] && exit; : > $S/live.txt; rm -f $S/$n.stops
SHOT=60 P1=0 P2=0 SECS=320 bash $S/town.sh $n SHADPS4_TIMELINE=$S/tl.go SHADPS4_LIVE=$S/live.txt SHADPS4_NATIVE_MODULE=$so "${X[@]}" > $S/$n.out 2>&1 & T=$!
until grep -q "^lup" $S/$n.stops 2>/dev/null; do sleep 2; kill -0 $T || exit 1; done; sleep 6
python3 -I $S/liveab.py $n $s $r "$@" | tee $S/$n.ab
bash $S/stop.sh; wait $T
