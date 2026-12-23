#!/bin/bash
# bench.sh <name> [VAR=VAL...]: garage scene, pauses the game there (constant work), averages the statistics of SECS (40) seconds and samples the command thread
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; cd ~/Progetti/TLOU2-ARM; n=$1; shift; secs=${SECS:-40}
(DUR=$((secs+250)) SECS=$((secs+16)) bash $S/score.sh $n VK_DRIVER_FILES=$PWD/opt/turnip/icd.json TU_DEBUG=sysmem SHADPS4_NATIVE_MODULE=$PWD/opt/rx/test/librx_final.so SHADPS4_LOD_SCALE=1.5 SHADPS4_SAMPLE_GPU_THREAD=/var/tmp/$n.smp "$@" > $S/$n.score 2>&1 &)
for i in $(seq 150); do sleep 2; grep -qE "^[0-9]{2}:[0-9]{2}:" $S/$n.score && break; grep -q "ended\|busy" $S/$n.score && exit 1; done
sleep 12; P=$(pgrep -f '^[^ ]*/shadps4 -g ' | head -1); cp /proc/$P/maps $S/$n.maps; echo options > $S/press; sleep 14
L=$(cat $S/$n.log); from=$(grep -ac "\[stats\]" $L); snap() { for t in /proc/$P/task/*; do echo "$(basename $t) $(awk '{print $14,$15}' $t/stat) $(tr ' ' _ < $t/comm)"; done; }
snap > $S/$n.th0; sleep 10; snap > $S/$n.th1
while ! grep -q "hottest\|ended" $S/$n.score; do sleep 2; done
sed 's/\x1b\[[0-9;]*m//g' $L | grep -a "\[stats\]" | tail -n +$((from+1)) | sed -E 's/.*\[stats\] ([0-9.]+) fps.*cpu ([0-9]+) idle ([0-9]+) \| draws ([0-9]+) dispatches ([0-9]+).*in the kernel ([0-9.]+).*gpu ([0-9.]+) Mcycles, ([0-9.]+) ms.*/\1 \2 \3 \4 \5 \6 \7 \8/' > $S/$n.still
awk '{for(i=1;i<=8;i++){s[i]+=$i; if(NR==1||$i<a[i])a[i]=$i; if(NR==1||$i>b[i])b[i]=$i}} END{split("fps cpu idle draws dispatches kernel Mcycles gpu_ms",N," "); for(i=1;i<=8;i++) printf "%s %.1f (%s-%s) | ",N[i],s[i]/NR,a[i],b[i]; print NR" samples"}' $S/$n.still
join <(sort $S/$n.th0) <(sort $S/$n.th1) | awk '{u=$5-$2;s=$6-$3; if(u+s>100) print u+s, u, s, $4}' | sort -rn | head -12 | tr '\n' ';'; echo; tail -1 $S/$n.score
