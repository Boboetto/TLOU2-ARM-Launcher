#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
# Usage: build-shadps4.sh [x86_64|arm64|all]
#   x86_64 : cross-compiled emulator that actually runs games (under FEX-Emu)
#   arm64  : native build, used for host-side tools (shader recompiler); cannot run games
source "$(dirname "$0")/common.sh"
TARGET="${1:-x86_64}"
BASE_COMMIT="$(cat "$REPO_ROOT/patches/SHADPS4_BASE_COMMIT")"

if [ ! -d "$SHADPS4_DIR/.git" ]; then
  log "Cloning shadPS4"
  git clone --recursive https://github.com/shadps4-emu/shadPS4.git "$SHADPS4_DIR"
fi

cd "$SHADPS4_DIR"
if git apply --reverse --check "$REPO_ROOT/patches/0001-shadps4-linux-arm64-and-cross-build.patch" 2>/dev/null; then
  log "shadPS4 patch already applied"
else
  log "Checking out tested commit $BASE_COMMIT and applying patches"
  git checkout --quiet "$BASE_COMMIT"
  git submodule update --init --recursive --quiet
  git apply "$REPO_ROOT/patches/0001-shadps4-linux-arm64-and-cross-build.patch"
fi
if ! git -C externals/libpng apply --reverse --check "$REPO_ROOT/patches/0002-libpng-genout-cross-target.patch" 2>/dev/null; then
  git -C externals/libpng apply "$REPO_ROOT/patches/0002-libpng-genout-cross-target.patch"
fi
if ! git -C externals/LibAtrac9 apply --reverse --check "$REPO_ROOT/patches/0003-libatrac9-single-precision-and-neon.patch" 2>/dev/null; then
  git -C externals/LibAtrac9 apply "$REPO_ROOT/patches/0003-libatrac9-single-precision-and-neon.patch"
fi

COMMON=(-G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_INTERPROCEDURAL_OPTIMIZATION=ON
        -DCMAKE_C_COMPILER_LAUNCHER=ccache -DCMAKE_CXX_COMPILER_LAUNCHER=ccache
        -DENABLE_DISCORD_RPC=OFF -DENABLE_UPDATER=OFF)

build_arm64() {
  log "Configuring native arm64 build"
  in_box cmake -S . -B build-arm64 "${COMMON[@]}" \
    -DCMAKE_C_COMPILER=clang -DCMAKE_CXX_COMPILER=clang++ \
    -DCMAKE_C_FLAGS="-mcpu=native" -DCMAKE_CXX_FLAGS="-mcpu=native" \
    -DCMAKE_EXE_LINKER_FLAGS="-fuse-ld=lld" -DCMAKE_SHARED_LINKER_FLAGS="-fuse-ld=lld"
  in_box ninja -C build-arm64 -j"$JOBS"
  log "Built $SHADPS4_DIR/build-arm64/shadps4"
}

build_x86_64() {
  [ -d "$SYSROOT_X86_64/usr/include" ] || "$REPO_ROOT/scripts/make-sysroot-x86_64.sh"
  log "Configuring x86_64 cross build"
  in_box env SYSROOT_X86_64="$SYSROOT_X86_64" cmake -S . -B build-x86_64 "${COMMON[@]}" \
    -DCMAKE_TOOLCHAIN_FILE="$REPO_ROOT/cmake/toolchain-x86_64-linux.cmake" \
    -DSYSROOT_X86_64="$SYSROOT_X86_64"
  in_box ninja -C build-x86_64 -j"$JOBS"
  log "Built $SHADPS4_DIR/build-x86_64/shadps4"
}

case "$TARGET" in
  arm64) build_arm64 ;;
  x86_64) build_x86_64 ;;
  all) build_arm64; build_x86_64 ;;
  *) echo "Usage: $0 [x86_64|arm64|all]" >&2; exit 1 ;;
esac
