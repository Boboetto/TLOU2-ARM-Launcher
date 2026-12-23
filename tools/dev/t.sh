#!/bin/bash
# usage: t.sh <name> <secs> <min_avail_mb> VAR=VAL...   (later settings override the defaults)
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; P=$HOME/Progetti/TLOU2-ARM; O=$P/opt
name=$1; secs=$2; min=$3; shift 3
cd $P || exit 1
# the flight recorder has to run before the game does (see blackbox.py)
systemctl --user is-active -q tlou2-blackbox || systemd-run --user --quiet --collect --unit=tlou2-blackbox --nice=10 -p AllowedCPUs=0-2 -p MemoryMax=200M python3 -I $S/blackbox.py $P/logs/blackbox laptop
touch $S/$name.start; [ -n "$COLD" ] && rm -rf ~/.local/share/shadPS4/cache   # COLD=1: without the shaders of earlier runs
u=$(TLOU2-ARM-Launcher/scripts/run-test-detached.sh 2 $secs LD_BIND_NOW=1 MESA_VK_ENABLE_SUBMIT_THREAD=1 SHADPS4_SRT_SYNC=2 SHADPS4_EOP_WAIT=6 SHADPS4_ZC_WRITE=1 SHADPS4_AUTO_PRESS_MS=1200 SHADPS4_BIN=$O/shadps4-arm64/shadps4 FEX_BIN=none SHADPS4_DMAHEAP=2 SHADPS4_SPARSE_WRITTEN=1 SHADPS4_ZERO_COPY_MIN_KB=64 SHADPS4_DMAHEAP_MAX_MB=5000 MIN_AVAIL_MB=$min SHADPS4_TLOU2_POOLS=1=830,4=858,a8=768 SHADPS4_NATIVE_MODULE=/var/home/armada/Progetti/TLOU2-ARM/opt/rx/librx_game.so SHADPS4_NATIVE_LIBS=/var/home/armada/Progetti/TLOU2-ARM/opt/rx/libs SHADPS4_HLE_LIBC_HOT=1 SHADPS4_CLAMP_ARRAY_LAYERS=1 SHADPS4_CRASH_TABLE=3b619c8,6c80,12,1cd0,1cc8,3b1ad98 SHADPS4_AUTO_SCREENSHOT=10 "$@") || exit 1
sleep 5; while systemctl --user is-active -q $u; do sleep 5; done
M=$(find logs -name 'run-*.mem.log' -newer $S/$name.start | sort | tail -1); [ -n "$M" ] || { echo "no run log: test did not start"; exit 1; }
L=${M%.mem.log}.out.log; echo "$u $(head -1 $M | cut -c1-8) $(tail -1 $M | cut -c1-90)"
echo "min avail: $(grep -oE 'avail=[0-9]+' $M | cut -d= -f2 | sort -n | head -1) MiB; stalls $(grep -ac 'WaitRegMem stalled' $L); T# $(grep -ac 'Rejecting invalid T#' $L)"
grep -aE "Critical|Assert" $L | head -3 | cut -c1-200
F=$(find ~/.local/share/shadPS4/screenshots -name '*.png' -newer $S/$name.start | sort | head -n -1); echo "$(echo "$F" | grep -c png) screenshots"
[ -n "$F" ] && magick montage $(echo "$F" | tail -12) -tile 4x -geometry 440x248+2+2 $S/$name.jpg && echo "$S/$name.jpg"
