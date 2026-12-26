#!/bin/bash
# One run of the talk with Jesse with the list of skipped barriers and, at film frame 3400, the packets of two frames.
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; F=$HOME/Progetti/TLOU2-ARM/work/light/trc.rgb; rm -f $F
( for i in $(seq 400); do [ "$(stat -c %s $F 2>/dev/null || echo 0)" -gt $((3400*43200)) ] && { touch /var/tmp/trc.out.go; break; }; sleep 1; done ) &
SECS=125 bash $S/scene.sh trc testjackson.tpl SHADPS4_TRACE_FILE=/var/tmp/trc.out SHADPS4_BARRIER_STATS=1; wait
