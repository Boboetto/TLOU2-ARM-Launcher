#!/bin/bash
# uttest.sh <name> [VAR=VAL...]: driver trace of 60 s of the heavy scene -> work/prof/<name>.txt
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/scratch}; cd ~/Progetti/TLOU2-ARM; n=$1; shift
rm -f $S/ut.go $S/ut.fifo; mkfifo $S/ut.fifo
python3 -I $S/fifo.py $S/ut.fifo $PWD/work/prof/$n.txt $S/ut.go 60 > $S/fifo.out 2>&1 &
( for i in $(seq 420); do grep -q '^[0-9][0-9]:[0-9][0-9]:' $S/$n.score 2>/dev/null && break; sleep 1; done; sleep 6; touch $S/ut.go ) &
SECS=${SECS:-30} bash $S/score.sh $n MESA_GPU_TRACES=print MESA_GPU_TRACEFILE=$S/ut.fifo SHADPS4_GPU_TRAIL=0 "$@" > $S/$n.score 2>&1
