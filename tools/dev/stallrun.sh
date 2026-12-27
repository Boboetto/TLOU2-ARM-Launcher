#!/bin/bash
# stallrun.sh <name> <seconds>: for a run with SHADPS4_STOP_FILE=/var/tmp/<name>.stops: notes in work/s/<name>.stall what all threads did whenever the picture stood still for more than 200 ms
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; rm -f /var/tmp/$1.stops
for i in $(seq 120); do p=$(pgrep -f '^[^ ]*/shadps4 -g ' | head -1); [ -n "$p" ] && break; sleep 1; done
[ -n "$p" ] && exec taskset -c 0-2 nice -n 5 $S/stall/stall $p /var/tmp/$1.stops $2 ${MS:-40} > $S/$1.stall 2>&1
