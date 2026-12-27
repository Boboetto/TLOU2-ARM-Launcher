#!/bin/bash
# roomab.sh <name> <s per part> <rounds> <liveab settings...> [-- VAR=VAL…]: compares settings in turns in Ellie's room, then ends the game
R=$HOME/Progetti/TLOU2-ARM; S=$R/work/s; cd $R; n=$1; s=$2; r=$3; shift 3; A=(); while [ $# -gt 0 ] && [ "$1" != -- ]; do A+=("$1"); shift; done; shift
[ -e $XDG_RUNTIME_DIR/tlou2-user-plays ] && exit; pgrep -f '^[^ ]*/shadps4 -g ' >/dev/null && exit
: > $S/live.txt; rm -f work/light/$n.rgb
frames() { echo $(($(stat -c %s work/light/$n.rgb 2>/dev/null || echo 0)/43200)); }
SECS=420 bash $S/scene.sh $n testhome.tpl SHADPS4_LIVE=$S/live.txt "$@" > $S/$n.out 2>&1 & T=$!
until [ $(frames) -ge 4500 ]; do sleep 2; kill -0 $T || exit 1; done; echo "in the room $(date +%T)"
python3 -I $S/liveab.py $n $s $r "${A[@]}" | tee $S/$n.ab
bash $S/stop.sh; wait $T
