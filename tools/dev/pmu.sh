#!/bin/bash
# pmu.sh <seconds> [thread name]: how well the processor runs the game's workers (per kind of core): instructions per cycle, stalls, misses per 1000 instructions
cd $HOME/Progetti/TLOU2-ARM; export LD_LIBRARY_PATH=opt/perf/lib LC_ALL=C
p=$(pgrep -f '^[^ ]*/shadps4 -g ' | head -1); T=$(for t in /proc/$p/task/*; do grep -q "${2:-NdJobWork}" $t/comm && basename $t; done | paste -sd,)
run() { taskset -c 0-2 opt/perf/perf stat -x\; -t $T $1 -- sleep ${2:-2} 2>&1; }
E=
for c in a510 a710 a715 x3; do E+=" -e {armv9_cortex_$c/cycles/u,armv9_cortex_$c/inst_retired/u,armv9_cortex_$c/stall_frontend/u,armv9_cortex_$c/stall_backend/u}"; F+=" -e {armv9_cortex_$c/inst_retired/u,armv9_cortex_$c/l1i_cache_refill/u,armv9_cortex_$c/l1i_tlb_refill/u,armv9_cortex_$c/itlb_walk/u}"; G+=" -e {armv9_cortex_$c/inst_retired/u,armv9_cortex_$c/l1d_cache_refill/u,armv9_cortex_$c/l2d_cache_refill/u,armv9_cortex_$c/dtlb_walk/u,armv9_cortex_$c/br_mis_pred/u}"; done
(run "$E" $1; run "$F" $1; run "$G" $1) | LC_ALL=C python3 -I work/s/pmu.py
