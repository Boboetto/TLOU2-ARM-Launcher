#!/bin/bash
# local build on the RP6 + install; stops on any failure
pgrep -f '^[^ ]*/shadps4 -g ' >/dev/null && { echo 'BUILD FAILED: a game is running'; exit 1; }
cd ~/Progetti/TLOU2-ARM; S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; O=opt/shadps4-arm64
if ! BUILD_NAME=build-arm64 LTO_JOBS=2 TLOU2-ARM-Launcher/scripts/safe-build.sh shadps4 > $S/build-rp6.log 2>&1; then echo "BUILD FAILED"; grep -E " error[: ]" -A4 $S/build-rp6.log | head -24 | cut -c1-200; exit 1; fi
cmp -s work/shadPS4/build-arm64/shadps4 $O/shadps4 && { echo "binary unchanged"; exit 1; }
cp work/shadPS4/build-arm64/shadps4 $O/shadps4.new && mv $O/shadps4.new $O/shadps4 && echo "build installed $(date +%H:%M)"
