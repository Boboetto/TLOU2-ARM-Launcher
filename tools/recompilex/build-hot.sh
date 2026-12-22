#!/bin/bash
# build-hot.sh <function list|all> [bytes per file] [jobs]: translates and compiles the listed functions into librx_hot.so
source ~/Progetti/TLOU2-ARM/TLOU2-ARM-Launcher/scripts/common.sh
cd ~/Progetti/TLOU2-ARM/work/rx
[ -n "$(emu_pids)" ] && { echo "a game runs"; exit 2; }
in_box true < /dev/null; CID="$(podman inspect -f '{{.Id}}' "$CONTAINER")"
systemctl --user set-property --runtime "libpod-$CID.scope" MemoryHigh=5G MemoryMax=6G MemorySwapMax=3G
in_box bash "$PWD/hot-inner.sh" "$1" "${2:-2800000}" "${3:-3}" "$(date +%H%M%S)" < /dev/null
