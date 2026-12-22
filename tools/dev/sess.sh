#!/bin/bash
# sess.sh <name> <duration> [VAR=VAL...]: prologue session, one picture a second; profiles the command thread in the first heavy scene
S=/tmp/claude-1000/s/147196593844/scratchpad; cd ~/Progetti/TLOU2-ARM; n=$1; d=$2; shift 2
pgrep -f '^[^ ]*/shadps4 -g ' >/dev/null && { echo busy; exit 1; }
(DUR=$d FROM=30 COUNT=60 setsid bash $S/pro.sh $n ${PRESS:-cross:75,cross:83,cross:92,cross:101,options:125,left:131,cross:135} SHADPS4_AUTO_SCREENSHOT=1 "$@" > $S/$n.sum 2>&1 &)
bash $S/watch.sh $n
