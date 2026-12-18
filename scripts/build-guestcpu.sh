#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
# Builds libshadguestcpu.so (cpu/) inside FEX's build tree, natively on the ARM64 handheld,
# with the same container memory cap as safe-build.sh.
source "$(dirname "$0")/common.sh"
FEX_SRC="${FEX_SRC:-$WORK_DIR/fex-src}"
BUILD="$FEX_SRC/build-guestcpu"
JOBS="${JOBS_SAFE:-3}"
if [ -n "$(emu_pids)" ]; then
  echo "build-guestcpu: the emulator is running, stop it first" >&2; exit 2
fi
in_box true
CID="$(podman inspect -f '{{.Id}}' "$CONTAINER")"
systemctl --user set-property --runtime "libpod-$CID.scope" MemoryHigh=5G MemoryMax=6G MemorySwapMax=3G
if [ ! -f "$BUILD/build.ninja" ]; then
  in_box cmake -S "$FEX_SRC" -B "$BUILD" -G Ninja -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_C_COMPILER=clang -DCMAKE_CXX_COMPILER=clang++ -DENABLE_LTO=OFF -DENABLE_CCACHE=ON \
    -DBUILD_TESTING=OFF -DBUILD_THUNKS=OFF -DBUILD_FEXCONFIG=OFF -DBUILD_STEAM_SUPPORT=OFF \
    -DCMAKE_POSITION_INDEPENDENT_CODE=ON \
    -DCMAKE_PROJECT_FEX_INCLUDE="$REPO_ROOT/cpu/fex_project.cmake"
fi
in_box nice -n 10 ninja -C "$BUILD" -j"$JOBS" shadguestcpu
log "Built $BUILD/libshadguestcpu.so"
