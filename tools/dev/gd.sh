#!/bin/bash
# gd.sh: builds the counter layer and measures the draws of the open gate scene per pipeline, then the plain passes without LRZ
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; cd $S/gpc
distrobox enter shadps4-dev -- bash -c "cd $S/gpc && clang -O2 -shared -fPIC -o libgpc.new gpc.c -lpthread" </dev/null 2>&1 | grep -E "error" | head
[ -s libgpc.new ] && mv libgpc.new libgpc.so || exit 1
cd $S; MODE=draw ROWS=90 bash gpcrun.sh gd1 > gd1.gout 2>&1; TU=sysmem,nolrz ROWS=30 bash gpcrun.sh gd2 > gd2.gout 2>&1; head -3 gd1.gout gd2.gout | cut -c1-200
