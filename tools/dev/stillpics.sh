#!/bin/bash
# stillpics.sh <name> <label=live settings>... [-- VAR=VAL…]: Ellie's room after its scene, standing still: one picture for each setting (liveab words, "-" = usual) from the very same view
R=$HOME/Progetti/TLOU2-ARM; S=$R/work/s; cd $R; n=$1; shift; A=(); while [ $# -gt 0 ] && [ "$1" != -- ]; do A+=("$1"); shift; done; shift
until ! pgrep -f '^[^ ]*/shadps4 -g ' >/dev/null; do sleep 2; done; sleep ${REST:-50}; [ -e $XDG_RUNTIME_DIR/tlou2-user-plays ] && exit
: > $S/live.txt; rm -f work/light/$n.rgb; D=~/.local/share/shadPS4/screenshots
frames() { echo $(($(stat -c %s work/light/$n.rgb 2>/dev/null || echo 0)/43200)); }
SECS=420 bash $S/scene.sh $n testhome.tpl SHADPS4_NATIVE_MODULE=$R/opt/rx/test/use/librx_game.so SHADPS4_AUTO_SCREENSHOT=4 SHADPS4_LIVE=$S/live.txt "$@" > $S/$n.out 2>&1 & T=$!
until [ $(frames) -ge 4650 ]; do sleep 2; kill -0 $T || exit 1; done
for a in "${A[@]}"; do l=${a%%=*}; w=${a#*=}; [ "$w" = - ] && : > $S/live.n || tr ',:' '\n=' <<< "$w" > $S/live.n; mv $S/live.n $S/live.txt; sleep 4; touch /var/tmp/sp.t; p=; for i in $(seq 40); do sleep 0.5; p=$(find $D -name 'CUSA10249_*game*' -newer /var/tmp/sp.t | sort | sed -n 2p); [ -n "$p" ] && break; done; echo "$l $p"; done | tee $S/$n.still
: > $S/live.txt; bash $S/stop.sh >/dev/null; wait $T
