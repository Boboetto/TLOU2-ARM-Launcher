#!/bin/bash
# hz.sh <name>: Ellie's room, the screen at 120, 60, 120, 60 Hz for 12 s each in one run: fps and pauses of the GPU. The screen always goes back to 120 Hz.
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; cd ~/Progetti/TLOU2-ARM; n=$1; G=/var/tmp/$n.go; rm -f $G /var/tmp/$n.gap /var/tmp/$n.hz work/light/$n.rgb
m() { kscreen-doctor output.DSI-1.mode.$1 >/dev/null 2>&1; }
trap 'm 1' EXIT; trap 'm 1; exit 1' INT TERM HUP
(trap 'm 1' EXIT; for i in $(seq 400); do sleep 1; [ $(($(stat -c %s work/light/$n.rgb 2>/dev/null || echo 0)/43200)) -ge 4150 ] && break; done
 L=$(cat $S/$n.log); for k in 1 2 1 2; do m $k; sleep 3; a=$(grep -ac "\[stats\]" $L); touch $G; sleep 9; echo "mode $k: $(sed 's/\x1b\[[0-9;]*m//g' $L | grep -a '\[stats\]' | tail -n +$((a+1)) | sed -E 's/.*\[stats\] ([0-9.]+) fps.*draws ([0-9]+) .*gpu ([0-9.]+) Mcycles, ([0-9.]+) ms.*/\1 \2 \3 \4/' | awk '{n++;for(i=1;i<5;i++)s[i]+=$i}END{printf "%.2f fps, %.0f draws, %.1f Mcycles, %.1f ms (%d samples)",s[1]/n,s[2]/n,s[3]/n,s[4]/n,n}')" >> /var/tmp/$n.hz; done; m 1) &
SECS=140 bash $S/scene.sh $n testjackson.tpl VK_ADD_LAYER_PATH=$S/gap VK_INSTANCE_LAYERS=VK_LAYER_TLOU2_gap GAP_OUT=/var/tmp/$n.gap GAP_GO=$G > $S/$n.res 2>&1; wait
cat /var/tmp/$n.hz; python3 -I $S/gapview.py /var/tmp/$n.gap | grep "per present"; kscreen-doctor -o | sed 's/\x1b\[[0-9;]*m//g' | grep Modes
