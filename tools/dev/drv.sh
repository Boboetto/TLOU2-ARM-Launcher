#!/bin/bash
# drv.sh: builds our copy of the Turnip driver inside the capped container, cooler while a core is above 72 C
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; cd ~/Progetti/TLOU2-ARM/work/turnip
pgrep -f '^[^ ]*/shadps4 -g ' >/dev/null && { echo "the game runs: FAILED"; exit 2; }
CID=$(podman inspect -f '{{.Id}}' shadps4-dev); systemctl --user set-property --runtime libpod-$CID.scope MemoryHigh=5G MemoryMax=6G MemorySwapMax=3G
now=balanced; armada-power profile balanced
distrobox enter shadps4-dev -- nice -n 10 ninja -C $PWD/build -j6 src/freedreno/vulkan/libvulkan_freedreno.so > $S/drv.log 2>&1 </dev/null & p=$!
while kill -0 $p 2>/dev/null; do t=$(cat /sys/class/thermal/thermal_zone*/temp 2>/dev/null | sort -rn | head -1)
 want=$now; [ $t -gt 72000 ] && want=eco; [ $t -lt 62000 ] && want=balanced; [ $want != $now ] && { armada-power profile $want; now=$want; }; sleep 0.5; done
wait $p; rc=$?; armada-power profile balanced
if [ $rc = 0 ]; then mkdir -p ~/Progetti/TLOU2-ARM/opt/turnip; cp build/src/freedreno/vulkan/libvulkan_freedreno.so ~/Progetti/TLOU2-ARM/opt/turnip/lib.new && mv ~/Progetti/TLOU2-ARM/opt/turnip/lib.new ~/Progetti/TLOU2-ARM/opt/turnip/libvulkan_freedreno.so
 printf '{"ICD": {"api_version": "1.4.335", "library_path": "%s"}, "file_format_version": "1.0.1", "takes_msm_handles": true}\n' ~/Progetti/TLOU2-ARM/opt/turnip/libvulkan_freedreno.so > ~/Progetti/TLOU2-ARM/opt/turnip/icd.json; echo "driver built $(date +%H:%M)"; else echo "FAILED"; grep -m5 "error:" $S/drv.log; fi
