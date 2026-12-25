#!/bin/bash
# meshes.sh <name> [VAR=VAL]: short ride, saves the meshes of three frames (/var/tmp/idx3) and says how many triangles could go
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; cd ~/Progetti/TLOU2-ARM; n=$1; shift; mkdir -p /var/tmp/idx3; rm -f /var/tmp/idx3/*; touch $S/meshes.begin
( for i in $(seq 400); do sleep 1; [ /var/tmp/$n.t0 -nt $S/meshes.begin ] && break; done; sleep 28; touch /var/tmp/idx3/go ) & w=$!
bash $S/mv.sh $n $S/ride0.steps SHADPS4_GAME_HEIGHT=540 SHADPS4_INDEX_DUMP=/var/tmp/idx3 SHADPS4_NATIVE_LIBS=$PWD/opt/rx/libs-x87 "$@" | grep -E "MEAN|hottest"; kill $w 2>/dev/null
ls /var/tmp/idx3 | wc -l; du -sh /var/tmp/idx3; nice $S/simp.bin /var/tmp/idx3 1
