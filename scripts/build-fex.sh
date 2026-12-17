#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
# Builds FEX-Emu (same release as ArmadaOS ships) with the signal-return fix, into ~/opt/fex.
# The system FEX is left untouched; the launcher runs shadPS4 with this one.
source "$(dirname "$0")/common.sh"
FEX_SRC="${FEX_SRC:-$WORK_DIR/fex-src}"
PREFIX="${FEX_PREFIX:-$HOME/opt/fex}"
BASE="$(cat "$REPO_ROOT/patches/FEX_BASE_COMMIT")"
[ -d "$FEX_SRC/.git" ] || git clone --filter=blob:none https://github.com/FEX-Emu/FEX.git "$FEX_SRC"
cd "$FEX_SRC"
if ! git apply --reverse --check "$REPO_ROOT/patches/fex-0001-sigreturn-restore-insyscallinfo.patch" 2>/dev/null; then
  git checkout --quiet "$BASE"
  git apply "$REPO_ROOT/patches/fex-0001-sigreturn-restore-insyscallinfo.patch"
fi
git submodule update --init --recursive --depth 1 --jobs 6
in_box cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_C_COMPILER=clang \
  -DCMAKE_CXX_COMPILER=clang++ -DBUILD_FEXCONFIG=OFF -DBUILD_TESTING=OFF -DBUILD_THUNKS=OFF \
  -DENABLE_LTO=ON -DCMAKE_INSTALL_PREFIX="$PREFIX"
in_box ninja -C build -j"$JOBS"
in_box ninja -C build install
log "Installed patched FEX to $PREFIX"
