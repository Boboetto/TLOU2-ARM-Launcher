#!/bin/bash
# play.sh <name> [VAR=VAL...]: a long run for the user to play (DUR seconds), with statistics and heat guard, without tricks for the menu
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; D=$HOME/Progetti/TLOU2-ARM/work/frames/$1; mkdir -p $D; n=$1; shift
bash $S/heat.sh $(( ${DUR:-1500} + 15 )) > $D/heat.txt &
bash $S/t.sh $n ${DUR:-1500} ${MIN:-160} SHADPS4_FRAME_STATS=1 SHADPS4_DUMP_FRAME_DIR=$D SHADPS4_GAME_HEIGHT=720 "$@"
L=$(ls -t ~/Progetti/TLOU2-ARM/logs/run-*.out.log | head -1); sed -E 's/\x1b\[[0-9;]*m//g' $L > $D/run.txt; wait; tail -1 $D/heat.txt
grep -a '\[stats\]' $D/run.txt | grep -oE '[0-9.]+ fps' | tail -n +12 | sort -n | awk '{v[NR]=$1} END{print "fps low/median/high",v[int(NR/10)+1],v[int(NR/2)+1],v[NR]}'
