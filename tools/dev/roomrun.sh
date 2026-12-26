#!/bin/bash
# roomrun.sh <name> <compare with> [VAR=VAL...]: the room, and what the kept shadow maps saved
cd ~/Progetti/TLOU2-ARM; n=$1; o=$2; shift 2
SECS=${SECS:-140} bash work/s/scene.sh $n testjackson.tpl "$@" > work/s/$n.res 2>&1; bash work/s/room.sh $o $n | head -2; tail -1 work/s/$n.res | cut -c1-200
sed 's/\x1b\[[0-9;]*m//g' $(cat work/s/$n.log) | grep -a "\[still\]\|\[shadows\]" | sed 's/.*\[\(still\|shadows\)\]/[\1]/' > /var/tmp/$n.still; tail -3 /var/tmp/$n.still; python3 -I work/s/flash.py $o $n | tail -3
