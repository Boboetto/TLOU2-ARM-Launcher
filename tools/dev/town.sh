#!/bin/bash
# town.sh <name> [VAR=VAL...]: goes on in the bar of Jackson (testtown.tpl), samples all threads there (P1 s from film frame FROM on), then skips the film (options, cross), walks and samples again (P2 s)
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; cd ~/Progetti/TLOU2-ARM; n=$1; shift; rm -f work/light/$n.rgb $S/$n.stops $S/$n.log $S/$n-?.th /var/tmp/$n-?.data
at() { echo $(($(stat -c %s work/light/$n.rgb 2>/dev/null || echo 0)/43200)); }
press() { [ -e $XDG_RUNTIME_DIR/tlou2-user-plays ] && exit; echo "$1 $2" > $S/press.n; mv $S/press.n $S/press; echo "$1 $(at)" >> $S/$n.stops; sleep $3; }
prof() { p=$(pgrep -f '^[^ ]*/shadps4 -g ' | head -1); [ -n "$p" ] || exit; a=$(for t in /proc/$p/task/*; do echo "$(basename $t) $(cut -d')' -f2 $t/stat | awk '{print $12+$13}')"; done); s=$(date +%s%N)
 LD_LIBRARY_PATH=$PWD/opt/perf/lib taskset -c 0-2 opt/perf/perf record -N -F 299 -g -p $p -o /var/tmp/$n-$1.data -- sleep $2 >/dev/null 2>&1; e=$(date +%s%N)
 for t in /proc/$p/task/*; do echo "$(basename $t) $(cut -d')' -f2 $t/stat | awk '{print $12+$13}') $(cat $t/comm)"; done > /var/tmp/$n.t2; echo "$a" > /var/tmp/$n.t1
 awk -v w=$(( (e-s)/1000000 )) 'NR==FNR{b[$1]=$2;next}{d=$2-b[$1]; c=$3; for(i=4;i<=NF;i++)c=c" "$i; if(d>w/1000*2) printf "%5.1f %% %s %s\n",d*1000/w,$1,c}' /var/tmp/$n.t1 /var/tmp/$n.t2 | sort -rn | head -30 > $S/$n-$1.th; echo "profile $1 at $(at) $(date +%T)" >> $S/$n.stops; }
draws() { sed 's/\x1b\[[0-9;]*m//g' "$(cat $S/$n.log 2>/dev/null || echo /dev/null)" 2>/dev/null | tail -c 60000 | grep -a "\[stats\]" | tail -1 | grep -aoE "draws [0-9]+" | cut -d' ' -f2; }
scene() { k=0; for i in $(seq ${1:-150}); do sleep 2; pgrep -f '^[^ ]*/shadps4 -g ' >/dev/null || { [ $i -gt 30 ] && exit; continue; }; d=$(draws); [ "${d:-0}" -ge 600 ] && k=$((k+1)) || k=0; [ $k -ge 3 ] && break; done; echo "scene with ${d:-0} draws at $(at) $(date +%T)" >> $S/$n.stops; }
(sleep 40; scene
 [ "${P1:-10}" -gt 0 ] && prof a ${P1:-10}; press options 150 2; press x 150 3; press left 150 1; press x 150 6; scene 40
 for w in ${WALK:-lup:3000}; do press ${w%:*} ${w#*:} 3.4; done; [ "${P2:-12}" -gt 0 ] && prof b ${P2:-12}
 [ -n "$GO" ] && { touch $GO; echo "counters $(at)" >> $S/$n.stops; sleep ${GOS:-25}; rm -f $GO; }) &
SECS=${SECS:-170} bash $S/scene.sh $n testtown.tpl SHADPS4_AUTO_SCREENSHOT=${SHOT:-10} "$@" > $S/$n.res 2>&1 </dev/null; wait
grep "mean fps" $S/$n.res; cat $S/$n.stops
