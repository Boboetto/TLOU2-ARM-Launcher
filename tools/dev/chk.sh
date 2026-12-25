#!/bin/bash
# chk.sh <name> [VAR=VAL]: short ride in which every 16th call of the CPU shaders runs on both sides; the results compared, calls saved in work/snap2
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; cd ~/Progetti/TLOU2-ARM; n=$1; shift
bash $S/mv.sh $n $S/ride0.steps SHADPS4_GAME_HEIGHT=540 SHADPS4_NATIVE_LIBS=$PWD/opt/rx/libs-x87 SHADPS4_CPU_SHADERS=check SHADPS4_CPU_SNAPSHOT=$PWD/work/snap2 "$@" | grep -E "MEAN|hottest"
grep -a "\[cpu-cs\] check" /var/tmp/$n.txt | sed 's/.*check [0-9]* of //' | awk '{h=$1; k[h]++; ms[h]+=$2; last[h]=last[h]"\n   "$0} END{for(h in k){print h, k[h] " checks, mean ms " ms[h]/k[h]; m=split(last[h],q,"\n"); for(i=2;i<=m&&i<8;i++)print q[i]}}' | cut -c1-260
