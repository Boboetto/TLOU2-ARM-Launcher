#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
# Builds a Fedora 44 x86_64 sysroot (headers + link libraries) for cross-compiling.
source "$(dirname "$0")/common.sh"

mkdir -p "$SYSROOT_X86_64"
log "Installing x86_64 packages into $SYSROOT_X86_64"
# rpm scriptlets can't run for a foreign arch, so they are skipped; the transaction may
# report failure at the end even though every file was unpacked.
in_box sudo dnf install -y --forcearch=x86_64 --installroot="$SYSROOT_X86_64" --releasever=44 \
  --use-host-config --setopt=tsflags=noscripts --setopt=install_weak_deps=False \
  glibc-devel libstdc++-devel gcc gcc-c++ libatomic vulkan-loader-devel vulkan-headers \
  libX11-devel libXext-devel libXrandr-devel libXcursor-devel libXi-devel libXScrnSaver-devel \
  libXtst-devel libXfixes-devel libXinerama-devel wayland-devel libxkbcommon-devel libdecor-devel \
  libdrm-devel mesa-libgbm-devel mesa-libEGL-devel alsa-lib-devel pulseaudio-libs-devel \
  pipewire-devel jack-audio-connection-kit-devel libudev-devel systemd-devel libusb1-devel \
  libevdev-devel openssl-devel zlib-ng-compat-devel libzstd-devel libuuid-devel libpng-devel || true

# Without scriptlets the usrmerge symlinks are missing: /lib64 ends up a real directory.
log "Fixing usrmerge layout"
in_box sudo bash -c "
  for d in lib64 sbin; do
    if [ -d '$SYSROOT_X86_64'/\$d ] && [ ! -L '$SYSROOT_X86_64'/\$d ]; then
      cp -a '$SYSROOT_X86_64'/\$d/. '$SYSROOT_X86_64'/usr/\$d/ && rm -rf '$SYSROOT_X86_64'/\$d && ln -s usr/\$d '$SYSROOT_X86_64'/\$d
    fi
  done"

for f in usr/lib64/crt1.o usr/lib64/libc.so usr/lib/gcc/x86_64-redhat-linux/16/libstdc++.so usr/include/vulkan/vulkan.h; do
  [ -e "$SYSROOT_X86_64/$f" ] || { echo "Missing $f in sysroot" >&2; exit 1; }
done
log "Sysroot ready"
