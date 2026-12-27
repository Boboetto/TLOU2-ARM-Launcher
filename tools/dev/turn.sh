#!/bin/bash
# turn.sh <name> [VAR=VAL...]: Ellie's room; from film frame FROM (4400) on turns the camera left in STEPS (14) steps (TILT 1-9, 5 = half; MS 250) and back again; film in work/light/<name>.rgb, S/<name>.stops = way, step, film frame. PL=1: the pass recorder keeps the frame of every stop in /var/tmp/pl-<name>
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; cd ~/Progetti/TLOU2-ARM; n=$1; shift; rm -f work/light/$n.rgb $S/$n.stops
if [ -n "$PL" ]; then P=/var/tmp/pl-$n; mkdir -p $P; [ -n "$(ls -A $P)" ] && { echo "$P is not empty"; exit 1; }; set -- SHADPS4_PASS_LOG=$P SHADPS4_PASS_LOG_MAX=${MAX:-64} SHADPS4_PASS_LOG_FROM=${FROM:-4400} "$@"; fi
at() { echo $(($(stat -c %s work/light/$n.rgb 2>/dev/null || echo 0)/43200)); }
(for i in $(seq 400); do sleep 1; [ $(at) -ge ${FROM:-4400} ] && break; done
 for way in ${WAYS:-left right}; do for k in $(seq ${STEPS:-14}); do [ -e $XDG_RUNTIME_DIR/tlou2-user-plays ] && exit; echo "r$way${TILT:-5} ${MS:-250}" > $S/press.n; mv $S/press.n $S/press
  sleep 1.4; [ -n "$P" ] && touch $P/want; sleep 0.3; echo "$way $k $(at)" >> $S/$n.stops; done; done) &
SECS=${SECS:-150} bash $S/scene.sh $n testjackson.tpl "$@" > $S/$n.res 2>&1 </dev/null; wait
grep "mean fps" $S/$n.res; wc -l < $S/$n.stops
