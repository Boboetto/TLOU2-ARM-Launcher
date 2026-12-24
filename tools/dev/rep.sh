#!/bin/bash
# rep.sh <file.cap> <shader.spv>...: is a dispatch slowed down by the ones before it? Time per dispatch, once and 16 times in a row, with nothing / constants and descriptors / the pipeline / a barrier in between (env N=16, DBG=<IR3_SHADER_DEBUG>)
cd ~/Progetti/TLOU2-ARM/work/s; pgrep -f '^[^ ]*/shadps4 -g ' >/dev/null && { echo "a game runs"; exit 1; }
export VK_DRIVER_FILES=$HOME/Progetti/TLOU2-ARM/opt/turnip/icd.json TU_DEBUG=sysmem IR3_SHADER_DEBUG=$DBG; [ -n "$DBG" ] && export MESA_SHADER_CACHE_DISABLE=true
c=$1; shift; N=${N:-16}
for f in "$@"; do one=$(RUNS=12 cap/cap $c $f 2>/dev/null | grep -o "best [0-9.]* ms" | cut -d' ' -f2); echo -n "$(basename $f) ${DBG}: once $one ms"
for h in 0 1 2 3; do t=$(TIMES=$N HOW=$h RUNS=12 cap/cap $c $f 2>/dev/null | grep -o "best [0-9.]* ms" | cut -d' ' -f2); awk -v t=$t -v n=$N -v o=$one -v h=$h 'BEGIN{split("nothing,descriptors,pipeline,barrier",N,","); printf " | %s %.4f (%.0f%%)",N[h+1],t/n,100*t/n/o}'; done; echo; done
