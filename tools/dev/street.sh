#!/bin/bash
# street.sh <name> [VAR=VAL...]: opening film, paused with Options in the memory of the street (about 2600 draws, limited by the processor); averages SECS (25) seconds of statistics and samples the command thread
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; cd ~/Progetti/TLOU2-ARM; n=$1; shift; secs=${SECS:-25}
while pgrep -f '^[^ ]*/shadps4 -g ' >/dev/null; do sleep 1; done
rm -f $S/$n.log; (SECS=200 bash $S/intro.sh $n SHADPS4_SAMPLE_GPU_THREAD=/var/tmp/$n.smp "$@" > $S/$n.iout 2>&1 &)
mine() { [ -f $S/$n.log ] && [ "$(ls -t logs/run-*.out.log | head -1)" = "$(cat $S/$n.log)" ] && pgrep -f '^[^ ]*/shadps4 -g ' >/dev/null; }
for i in $(seq 75); do sleep 2; mine && break; done; mine || { echo "the game is not running"; exit 1; }
python3 -I -u $S/cue2.py work/light/$n.rgb /var/tmp/$n.seen 220 > $S/$n.cue & c=$!
while kill -0 $c 2>/dev/null; do sleep 0.5; mine || { kill $c; echo "the game has ended"; exit 1; }; grep -q street $S/$n.cue && break; done; kill $c 2>/dev/null
grep -q street $S/$n.cue || { echo "scene not seen"; mine && bash $S/stop.sh; exit 1; }
P=$(pgrep -f '^[^ ]*/shadps4 -g ' | head -1); cp /proc/$P/maps $S/$n.maps; sleep ${WAIT:-0.5}; echo options > $S/press; date +"paused %T"; sleep 9
L=$(cat $S/$n.log); from=$(grep -ac "\[stats\]" $L); snap() { for t in /proc/$P/task/*; do echo "$(basename $t) $(awk '{print $14,$15}' $t/stat) $(tr ' ' _ < $t/comm)"; done; }
snap > $S/$n.th0; sleep 10; snap > $S/$n.th1; sleep $((secs-10)); echo "samples $(($(stat -c %s /var/tmp/$n.smp)/128))"
sed 's/\x1b\[[0-9;]*m//g' $L | grep -a "\[stats\]" | tail -n +$((from+1)) | sed -E 's/.*\[stats\] ([0-9.]+) fps.*cpu ([0-9]+) idle ([0-9]+) \| draws ([0-9]+) dispatches ([0-9]+).*in the kernel ([0-9.]+).*gpu ([0-9.]+) Mcycles, ([0-9.]+) ms.*/\1 \2 \3 \4 \5 \6 \7 \8/' | grep -E '^[0-9. ]+$' > $S/$n.still
f=$(ls -t ~/.local/share/shadPS4/screenshots/*game* | head -1); mine && bash $S/stop.sh
awk '{for(i=1;i<=8;i++){s[i]+=$i; if(NR==1||$i<a[i])a[i]=$i; if(NR==1||$i>b[i])b[i]=$i}} END{split("fps cpu idle draws dispatches kernel Mcycles gpu_ms",N," "); for(i=1;i<=8;i++) printf "%s %.1f (%s-%s) | ",N[i],s[i]/NR,a[i],b[i]; print NR" samples"}' $S/$n.still
join <(sort $S/$n.th0) <(sort $S/$n.th1) | awk '{u=$5-$2;s=$6-$3; if(u+s>60) print u+s, u, s, $4}' | sort -rn | head -14 | tr '\n' ';'; echo; echo $f
