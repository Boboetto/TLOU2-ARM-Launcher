#!/bin/bash
# pro.sh <name> <presses> [VAR=VAL...]: run with the recompiled game and button presses; montage of the pictures from the first press on
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; cd ~/Progetti/TLOU2-ARM; n=$1; k=$2; shift 2
DUR=${DUR:-240} bash $S/play.sh $n SHADPS4_NATIVE_MODULE=$PWD/opt/rx/librx_game.so SHADPS4_NATIVE_HOT= SHADPS4_AUTO_SCREENSHOT=5 SHADPS4_AUTO_PRESS_MS=350 SHADPS4_AUTO_PRESS=$k "$@" > $S/$n.out 2>&1
tail -7 $S/$n.out | cut -c1-200
F=$(find ~/.local/share/shadPS4/screenshots -name '*.png' -newer $S/$n.start | sort); echo "$F" | sed 's/.*2026[0-9]*_\([0-9]*\)_.*/\1/' | tr '\n' ' '
magick montage $(echo "$F" | tail -n +${FROM:-10} | head -${COUNT:-30}) -tile 6x -geometry 296x166+2+2 $S/$n-p.jpg
