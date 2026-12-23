#!/bin/bash
# eye.sh <name>: counts light dips and flickering parts in work/light/<name>.rgb (score.sh NAME ... SHADPS4_LIGHT_WATCH=25 SHADPS4_LIGHT_FILE=...)
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; F=$S/../light/$1.rgb; N=$(( $(stat -c %s $F) / 43200 ))
echo "$N frames"; $S/sun/sun $F 2 | tail -6; $S/sun/pop $F 600 | head -6; cd /tmp
A=$(( N > 900 ? N - 900 : 1 )); $S/sun/osc $F $A $N | tail -1; $S/sun/step $F $A $N 8 | fold -w 180 | tail -8
