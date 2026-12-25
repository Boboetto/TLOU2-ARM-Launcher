#!/bin/bash
# mix.sh <name> [VAR=VAL]: one ride for four answers: triangles (/var/tmp/idx2), code still on FEX, new C library, waits per frame
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; cd ~/Progetti/TLOU2-ARM; n=$1; shift; rm -f /var/tmp/idx2/*
( for i in $(seq 400); do sleep 1; [ -e /var/tmp/$n.t0 ] && [ /var/tmp/$n.t0 -nt $S/mix.begin ] && break; done; sleep 50; touch /var/tmp/idx2/go ) & w=$!
touch $S/mix.begin; bash $S/mv.sh $n $S/ride1.steps SHADPS4_GAME_HEIGHT=540 SHADPS4_INDEX_DUMP=/var/tmp/idx2 SHADPS4_JIT_CALLS=1 SHADPS4_TIMELINE=1 SHADPS4_NATIVE_LIBS=$PWD/opt/rx/libs-x87 "$@"; kill $w 2>/dev/null
echo "== FEX"; grep -a "without a translation" -A14 /var/tmp/$n.txt | tail -32 | cut -c1-220
echo "== waits"; python3 -I $S/tline.py /var/tmp/$n.txt -1 | head -40 | cut -c1-260
echo "== triangles"; ls /var/tmp/idx2 | wc -l; python3 -I $S/tris.py /var/tmp/idx2 1 | head -16
