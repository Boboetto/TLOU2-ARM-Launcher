#!/bin/bash
# cpuprof.sh <name> <film frame> <seconds> [VAR=VAL...]: testjackson run with a sample of all threads from that film frame on; per thread and per function
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; cd ~/Progetti/TLOU2-ARM; n=$1; at=$2; l=$3; shift 3
rm -f work/light/$n.rgb /var/tmp/$n.data
(for i in $(seq 400); do sleep 1; [ $(($(stat -c %s work/light/$n.rgb 2>/dev/null || echo 0)/43200)) -ge $at ] && break; done
 p=$(pgrep -f '^[^ ]*/shadps4 -g ' | head -1); [ -n "$p" ] || exit; export LD_LIBRARY_PATH=$PWD/opt/perf/lib
 a=$(for t in /proc/$p/task/*; do echo "$(basename $t) $(cut -d')' -f2 $t/stat | awk '{print $12+$13}')"; done); s=$(date +%s%N)
 taskset -c 0-2 opt/perf/perf record -N -F 299 -g -p $p -o /var/tmp/$n.data -- sleep $l >/dev/null 2>&1
 e=$(date +%s%N); for t in /proc/$p/task/*; do echo "$(basename $t) $(cut -d')' -f2 $t/stat | awk '{print $12+$13}') $(cat $t/comm)"; done > /var/tmp/$n.t2; echo "$a" > /var/tmp/$n.t1
 awk -v w=$(( (e-s)/1000000 )) 'NR==FNR{b[$1]=$2;next}{d=$2-b[$1]; c=$3; for(i=4;i<=NF;i++)c=c" "$i; if(d>w/1000*2) printf "%5.1f %% %s %s\n",d*1000/w,$1,c}' /var/tmp/$n.t1 /var/tmp/$n.t2 | sort -rn | head -30 > $S/$n.threads) &
SECS=125 bash $S/scene.sh $n testjackson.tpl "$@" > $S/$n.res 2>&1; wait; cat $S/$n.threads
