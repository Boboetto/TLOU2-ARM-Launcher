#!/bin/bash
# pgoab.sh <name> <stage> <old emulator> <new emulator>: the two in turns (old new new old) at the same place: fps and the emulator's work per frame. The new one stays installed
R=$HOME/Progetti/TLOU2-ARM; S=$R/work/s; B=$R/opt/shadps4-arm64/shadps4; n=$1; st=$2; old=$3; new=$4; cd $R
put() { until ! pgrep -f '^[^ ]*/shadps4 -g ' >/dev/null; do sleep 2; done; cp "$1" $B.new && mv $B.new $B; }
trap 'put "$new"' EXIT; i=0
for x in ${ORDER:-old new new old}; do [ -e $XDG_RUNTIME_DIR/tlou2-user-plays ] && exit; i=$((i+1)); put "${!x}"; echo "== $x"
  REST=45 WARM=${WARM:-30} SHOT=0 NOCOST=SHADPS4_EMPTY=1 bash $S/at.sh $n$i $st 'python3 -I $S/liveab.py $n 10 3 "same=-" 2>&1 | tail -1' $EXTRA | grep "^same\|low"; done
