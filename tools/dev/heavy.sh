#!/bin/bash
# heavy.sh <name> [VAR=VAL...]: loads the garage with the gate open (2780 draws, no film before it), averages SECS (25) seconds, samples the command thread into /var/tmp/<name>.smp and prints the profile (PROFILE=0: only the statistics)
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; cd ~/Progetti/TLOU2-ARM; n=$1; shift
while pgrep -f '^[^ ]*/shadps4 -g ' >/dev/null; do sleep 1; done
[ "${PROFILE:-1}" = 1 ] && set -- SHADPS4_SAMPLE_GPU_THREAD=/var/tmp/$n.smp "$@"
rm -f $S/$n.log $S/$n.maps
(TPL=testgarage.tpl SECS=${SECS:-25} bash $S/score.sh $n VK_DRIVER_FILES=$PWD/opt/turnip/icd.json TU_DEBUG=sysmem SHADPS4_LOD_SCALE=${LOD:-1.5} "$@" > $S/$n.score 2>&1; echo "score ended" >> $S/$n.score) &
for i in $(seq 240); do sleep 1; grep -q "score ended" $S/$n.score 2>/dev/null && break
  if [ ! -s $S/$n.maps ] && grep -q "menu passed" $S/$n.score 2>/dev/null; then sleep 8; P=$(pgrep -f '^[^ ]*/shadps4 -g ' | head -1); [ -n "$P" ] && cp /proc/$P/maps $S/$n.maps; fi; done
wait; L=$(cat $S/$n.log)
sed 's/\x1b\[[0-9;]*m//g' $L | grep -a "\[stats\]" | sed -E 's/.*\[stats\] ([0-9.]+) fps.*cpu ([0-9]+) idle ([0-9]+) \| draws ([0-9]+) dispatches ([0-9]+).*in the kernel ([0-9.]+).*gpu ([0-9.]+) Mcycles, ([0-9.]+) ms.*/\1 \2 \3 \4 \5 \6 \7 \8/' | grep -E '^[0-9. ]+$' | awk '$4>2600' | tail -n +4 | tail -14 > $S/$n.still
awk '{for(i=1;i<=8;i++){s[i]+=$i; if(NR==1||$i<a[i])a[i]=$i; if(NR==1||$i>b[i])b[i]=$i}} END{split("fps cpu idle draws dispatches kernel Mcycles gpu_ms",N," "); for(i=1;i<=8;i++) printf "%s %.1f (%s-%s) | ",N[i],s[i]/NR,a[i],b[i]; print NR" samples"}' $S/$n.still
[ "${PROFILE:-1}" = 1 ] && LAST=${LAST:-24000} python3 -I $S/usamp.py $S/$n.maps /var/tmp/$n.smp ${TOP:-60}
