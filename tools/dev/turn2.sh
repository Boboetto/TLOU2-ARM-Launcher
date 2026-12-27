#!/bin/bash
# turn2.sh <name> [VAR=VAL...]: Ellie's room; from film frame FROM (4400) on walks from the door to the middle (WALK "lup 2200") and turns the camera there to and fro ROUNDS (4) times; film in work/light/<name>.rgb, S/<name>.stops = what, film frame. Shows whether walls or lamps depend on the view.
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; cd ~/Progetti/TLOU2-ARM; n=$1; shift; rm -f work/light/$n.rgb $S/$n.stops
at() { echo $(($(stat -c %s work/light/$n.rgb 2>/dev/null || echo 0)/43200)); }
press() { [ -e $XDG_RUNTIME_DIR/tlou2-user-plays ] && exit; echo "$1 $2" > $S/press.n; mv $S/press.n $S/press; sleep $3; echo "$1 $(at)" >> $S/$n.stops; }
(for i in $(seq 420); do sleep 1; [ $(at) -ge ${FROM:-4400} ] && break; done
 set -- ${WALK:-lup 2200}; press $1 $2 4
 for r in $(seq ${ROUNDS:-4}); do for way in left left left right right right right right right left left left; do press r${way}5 ${MS:-400} 1.8; done; done) &
SECS=${SECS:-280} bash $S/scene.sh $n testjackson.tpl "$@" > $S/$n.res 2>&1 </dev/null; wait
grep "mean fps" $S/$n.res; wc -l < $S/$n.stops
