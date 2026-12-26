#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
# Builds a private copy of the Turnip driver (Adreno, Vulkan) with patches/turnip-*.patch into
# opt/turnip. Nothing of the system is replaced: only a game started with
#   VK_DRIVER_FILES=<project>/opt/turnip/icd.json TU_DEBUG=sysmem
# uses it.
source "$(dirname "$0")/common.sh"
MESA_VERSION="${MESA_VERSION:-26.2.6}"
SRC="$WORK_DIR/turnip/mesa-$MESA_VERSION"
BUILD="$WORK_DIR/turnip/build"
OUT="$PROJECT_DIR/opt/turnip"
JOBS="${JOBS_SAFE:-6}"
if [ -n "$(emu_pids)" ]; then
  echo "build-turnip: the emulator is running, stop it first" >&2; exit 2
fi
mkdir -p "$WORK_DIR/turnip" "$OUT"
if [ ! -d "$SRC" ]; then
  curl -fL -o "$SRC.tar.xz" "https://archive.mesa3d.org/mesa-$MESA_VERSION.tar.xz"
  tar -C "$WORK_DIR/turnip" -xf "$SRC.tar.xz"
  for p in "$REPO_ROOT"/patches/turnip-*.patch; do patch -d "$SRC" -p1 <"$p"; done
fi
in_box true
CID="$(podman inspect -f '{{.Id}}' "$CONTAINER")"
systemctl --user set-property --runtime "libpod-$CID.scope" MemoryHigh=5G MemoryMax=6G MemorySwapMax=3G
if [ ! -f "$BUILD/build.ninja" ]; then
  # Packages: meson flex bison python3-mako python3-pyyaml python3-packaging wayland-protocols-devel
  # libdrm-devel wayland-devel libxcb-devel libX11-devel libXrandr-devel libxshmfence-devel
  # xcb-util-keysyms-devel libXext-devel zlib-devel libzstd-devel expat-devel elfutils-libelf-devel
  # systemd-devel libdisplay-info-devel
  in_box meson setup "$BUILD" "$SRC" --buildtype=release -Db_ndebug=true \
    -Dvulkan-drivers=freedreno -Dfreedreno-kmds=msm -Dgallium-drivers= -Dplatforms=wayland,x11 \
    -Dopengl=false -Dgles1=disabled -Dgles2=disabled -Degl=disabled -Dglx=disabled -Dllvm=disabled \
    -Dc_args=-mcpu=cortex-x3+nosve -Dcpp_args=-mcpu=cortex-x3+nosve
fi
in_box nice -n 10 ninja -C "$BUILD" -j"$JOBS" src/freedreno/vulkan/libvulkan_freedreno.so
cp "$BUILD/src/freedreno/vulkan/libvulkan_freedreno.so" "$OUT/lib.new"
mv "$OUT/lib.new" "$OUT/libvulkan_freedreno.so"
printf '{"ICD": {"api_version": "1.4.335", "library_path": "%s"}, "file_format_version": "1.0.1", "takes_msm_handles": true}\n' \
  "$OUT/libvulkan_freedreno.so" >"$OUT/icd.json"
log "Built $OUT/libvulkan_freedreno.so"
