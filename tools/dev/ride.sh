#!/bin/bash
# ride.sh <name> [VAR=VAL...]: autosave scene with profile, clock A/B of the fast core (CAP=seconds, default 64), then system calls of the command thread
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; cd ~/Progetti/TLOU2-ARM; n=$1; shift; mkdir -p work/light; CAP=${CAP:-64}
(PROF=${PROF-1} DUR=${DUR:-$((CAP+330))} SECS=$((CAP+16)) bash $S/score.sh $n VK_DRIVER_FILES=$PWD/opt/turnip/icd.json TU_DEBUG=sysmem SHADPS4_NATIVE_MODULE=$PWD/opt/rx/test/librx_final.so SHADPS4_LOD_SCALE=1.5 SHADPS4_AUTO_SCREENSHOT=10 SHADPS4_LIGHT_WATCH=25 SHADPS4_LIGHT_FILE=$PWD/work/light/$n.rgb "$@" > $S/$n.score 2>&1 &)
for i in $(seq 150); do sleep 2; grep -qE "^[0-9]{2}:[0-9]{2}:" $S/$n.score && break; grep -q "ended\|busy" $S/$n.score && { cat $S/$n.score; exit 1; }; done
[ -n "$PROF" -o -z "${PROF+x}" ] && sleep 34 || sleep 18
python3 -I $S/capab.py $(cat $S/$n.log) $CAP ${HIGH:-2476800}; python3 -I $S/cores.py $(pgrep -f '^[^ ]*/shadps4 -g ' | head -1) 4; bash $S/sysc.sh 3
while ! grep -q "hottest\|ended\|^waits" $S/$n.score; do sleep 2; done; sleep 3; tail -8 $S/$n.score | cut -c1-400
L=$(cat $S/$n.log); sed 's/\x1b\[[0-9;]*m//g' $L | grep -a "\[compile\]" | sed 's/.*\[compile\]//' | awk '{print; s+=$3; p+=$9} END{print "total ms:",s,p}' | tail -12
sed 's/\x1b\[[0-9;]*m//g' $L | grep -a "\[overlap\]" | sed 's/.*\[overlap\]//' | cut -c1-160 | sort | uniq -c | head -12
python3 -I $S/swing.py work/light/$n.rgb 80 | tail -1; journalctl -k --since "9 min ago" --no-pager | grep -c "hangcheck recover"
