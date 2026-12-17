#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
# Creates the Fedora build container and exposes the host FEX-Emu inside it.
# Nothing is installed on the (immutable) host.
source "$(dirname "$0")/common.sh"

if ! distrobox list | grep -qw "$CONTAINER"; then
  log "Creating distrobox $CONTAINER"
  distrobox create --yes --name "$CONTAINER" --image registry.fedoraproject.org/fedora:44
fi

log "Installing toolchain and libraries"
in_box sudo dnf install -y --setopt=install_weak_deps=False \
  clang lld llvm cmake ninja-build ccache git pkgconf-pkg-config cargo rust \
  vulkan-loader-devel vulkan-headers vulkan-tools glslang SDL3-devel \
  openssl-devel ffmpeg-free-devel zlib-ng-compat-devel libzstd-devel libuuid-devel libpng-devel \
  alsa-lib-devel pulseaudio-libs-devel pipewire-devel jack-audio-connection-kit-devel \
  libX11-devel libXext-devel libXrandr-devel libXcursor-devel libXi-devel libXScrnSaver-devel \
  libXtst-devel libXfixes-devel libXinerama-devel wayland-devel libxkbcommon-devel libdecor-devel \
  libdrm-devel mesa-libgbm-devel mesa-libEGL-devel libudev-devel libusb1-devel libevdev-devel

log "Exposing host FEX-Emu inside the container"
in_box bash -c '
  for f in /run/host/usr/bin/FEX*; do sudo ln -sf "$f" "/usr/bin/$(basename "$f")"; done
  for f in /run/host/usr/lib64/libFEXCore.so*; do [ -e "/usr/lib64/$(basename "$f")" ] || sudo ln -s "$f" /usr/lib64/; done
  for d in /usr/lib64/fex-emu /usr/share/fex-emu /usr/share/guestos; do
    [ -e "$d" ] || { [ -e "/run/host$d" ] && sudo ln -s "/run/host$d" "$d"; } || true
  done'
log "Container ready"
