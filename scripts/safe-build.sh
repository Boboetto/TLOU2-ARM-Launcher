#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
# Incremental rebuild of shadPS4 that cannot freeze the handheld.
#
# Usage: safe-build.sh [ninja target]   (default: shadps4)
#
# - refuses to run while the emulator is running (game + ThinLTO link do not fit in 12 GB);
# - caps the whole build container's RAM/swap for as long as it runs, so a runaway
#   compiler/linker is killed by the kernel instead of thrashing the system;
# - limits compile jobs and ThinLTO backend threads.
# BUILD_NAME (env): build folder, default build-x86_64; build-arm64 for the native one.
# Tunables (env): JOBS (default 3), LTO_JOBS (default 3), BOX_MEM_HIGH, BOX_MEM_MAX, BOX_SWAP_MAX.
source "$(dirname "$0")/common.sh"
TARGET="${1:-shadps4}"
BUILD_NAME="${BUILD_NAME:-build-x86_64}"
JOBS="${JOBS_SAFE:-3}"
LTO_JOBS="${LTO_JOBS:-3}"
BOX_MEM_HIGH="${BOX_MEM_HIGH:-5G}"
BOX_MEM_MAX="${BOX_MEM_MAX:-6G}"
BOX_SWAP_MAX="${BOX_SWAP_MAX:-3G}"

if [ -n "$(emu_pids)" ]; then
  echo "safe-build: the emulator is running, stop it first" >&2; exit 2
fi
in_box true   # make sure the container is up
CID="$(podman inspect -f '{{.Id}}' "$CONTAINER")"
SCOPE="libpod-$CID.scope"
systemctl --user set-property --runtime "$SCOPE" \
  MemoryHigh="$BOX_MEM_HIGH" MemoryMax="$BOX_MEM_MAX" MemorySwapMax="$BOX_SWAP_MAX"
log "Container capped at $BOX_MEM_MAX RAM + $BOX_SWAP_MAX swap; building $TARGET with -j$JOBS, ThinLTO jobs $LTO_JOBS"

cd "$SHADPS4_DIR"
# The cache makes a link after a small change take seconds instead of minutes.
FLAGS="-fuse-ld=lld -Wl,--thinlto-jobs=$LTO_JOBS -Wl,--thinlto-cache-dir=lto-cache -Wl,--thinlto-cache-policy=cache_size_bytes=2g"
if ! grep -q -- "--thinlto-jobs=$LTO_JOBS -Wl,--thinlto-cache-dir" "$BUILD_NAME"/CMakeCache.txt; then
  in_box env SYSROOT_X86_64="$SYSROOT_X86_64" cmake -B "$BUILD_NAME" -DCMAKE_EXE_LINKER_FLAGS="$FLAGS" >/dev/null
fi
rc=0
in_box nice -n 10 ninja -C "$BUILD_NAME" -j"$JOBS" "$TARGET" || rc=$?
if [ $rc -ne 0 ] && journalctl --user --since "-10 min" -q --no-pager 2>/dev/null | grep -q "$SCOPE.*oom"; then
  echo "safe-build: the build ran out of its memory cap; retry with JOBS_SAFE=1 LTO_JOBS=1" >&2
fi
exit $rc
