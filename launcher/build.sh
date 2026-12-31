#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
# Usage: launcher/build.sh [x86_64|aarch64]   (needs podman; result in launcher/dist/<arch>/)
#        launcher/build.sh here   (cargo and SDL3-devel of this very machine)
# aarch64 also needs a Fedora 44 sysroot: SYSROOT_AARCH64 (only read).
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
if [ "${1:-}" = here ]; then
  arch=$(uname -m); export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$PWD/target/here}"
  [ "$arch" = aarch64 ] && export RUSTFLAGS="${RUSTFLAGS:--Ctarget-cpu=cortex-a76}"
  cargo build --release --locked
  install -Dm755 "$CARGO_TARGET_DIR/release/tlou2-arm-launcher" "dist/$arch/tlou2-arm-launcher"; ls -l "dist/$arch"; exit
fi
arch="${1:-aarch64}"; image=tlou2-launcher-build
podman image exists "$image" || podman build -t "$image" -f Containerfile .
opts=(--rm --security-opt label=disable -v "$PWD:/src" -w /src -e CARGO_TARGET_DIR=/src/target/box -v tlou2-launcher-cargo:/opt/cargo/registry)
case "$arch" in
  x86_64) ;;
  aarch64)
    sysroot="${SYSROOT_AARCH64:-$HOME/tlou2-build/sysroot-aarch64}"
    opts+=(-v "$sysroot:/sysroot:ro" -e CARGO_TARGET_AARCH64_UNKNOWN_LINUX_GNU_LINKER=clang
      -e "CARGO_TARGET_AARCH64_UNKNOWN_LINUX_GNU_RUSTFLAGS=-Clink-arg=--target=aarch64-linux-gnu -Clink-arg=--sysroot=/sysroot -Clink-arg=-fuse-ld=lld -L/opt/arm/usr/lib64 -Clink-arg=-Wl,--allow-shlib-undefined -Ctarget-cpu=cortex-a76") ;;
  *) echo "usage: $0 [x86_64|aarch64]" >&2; exit 1 ;;
esac
[ -n "${GENTLE:-}" ] && opts+=(--cpus "$GENTLE" -e CARGO_BUILD_JOBS=1) # an old laptop: GENTLE=0.45
podman run "${opts[@]}" "$image" cargo build --release --locked --target "$arch-unknown-linux-gnu"
mkdir -p "dist/$arch"
cp "target/box/$arch-unknown-linux-gnu/release/tlou2-arm-launcher" "dist/$arch/"
ls -l "dist/$arch"
