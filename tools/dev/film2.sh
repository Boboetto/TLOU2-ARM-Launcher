#!/bin/bash
# the whole opening film twice with the new build: first to fill the shader cache (it starts anew), then for speed, stops and sound
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; cd ~/Progetti/TLOU2-ARM; R="SHADPS4_NATIVE_MODULE=$PWD/opt/rx/test/librx_catch.so SHADPS4_TIME_LOG=1"
for n in ${@:-fi2 fi3}; do
  rm -f work/light/$n.rgb; (timeout 480 python3 -I $S/stall.py work/light/$n.rgb /var/tmp/$n 440 > $S/$n.stalls 2>&1 &)
  SECS=285 bash $S/intro.sh $n $R > $S/$n.iout 2>&1; pkill -f "$S/stall.py work/light/$n.rgb"; pkill -f "$S/score.sh $n "; date +"$n ended %T"; sleep 5
done
