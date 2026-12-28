#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
# Adds a disk swap file below ZRAM so heavy games slow down instead of being OOM-killed, and the
# tlou2-memory service: ZRAM-friendly VM settings only while shadPS4 runs (no global sysctl file).
# (The DMA-BUF system heap is enabled per game session by game-session.sh, not here.)
# Running it again is safe: an existing swap file is kept.
# Usage: sudo scripts/setup-swapfile.sh [size, default 12g]
set -euo pipefail
SIZE="${1:-12g}"
DIR=/var/swap
FILE=$DIR/swapfile
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }

if ! swapon --show=NAME --noheadings | grep -qx "$FILE"; then
  if [ ! -f "$FILE" ]; then
    if [ "$(findmnt -no FSTYPE -T /var)" = btrfs ]; then
      [ -d "$DIR" ] || btrfs subvolume create "$DIR"
      btrfs filesystem mkswapfile --size "$SIZE" "$FILE"   # creates a NOCOW, preallocated file
    else
      mkdir -p "$DIR"; fallocate -l "$SIZE" "$FILE"; chmod 600 "$FILE"; mkswap "$FILE"
    fi
  fi
  swapon -p 10 "$FILE"            # ZRAM keeps priority 100: it is used first
fi
grep -q "^$FILE " /etc/fstab || echo "$FILE none swap defaults,pri=10,nofail 0 0" >> /etc/fstab

# ZRAM-friendly VM settings, only while the game runs (scripts/tlou2-memory). Older versions wrote
# them to /etc/sysctl.d for the whole system: that file is removed and the distro values come back.
HERE="$(cd "$(dirname "$0")" && pwd)"
install -Dm755 "$HERE/tlou2-memory" /etc/tlou2-arm/tlou2-memory
install -Dm644 "$HERE/tlou2-memory.service" /etc/systemd/system/tlou2-memory.service
if [ -f /etc/sysctl.d/90-tlou2-arm-memory.conf ]; then
  rm -f /etc/sysctl.d/90-tlou2-arm-memory.conf
  sysctl -q --system || true   # unrelated distro keys may fail; min_free_kbytes returns at reboot
fi
systemctl daemon-reload
systemctl enable tlou2-memory.service >/dev/null 2>&1
systemctl restart tlou2-memory.service
systemctl is-active --quiet tlou2-memory.service && echo "tlou2-memory active (journalctl -t tlou2-memory)"

# Optional (MSM_EVICTION=1): let the msm GPU driver swap out idle GPU buffers. Off by default:
# in testing it did not lower the memory peak of shadPS4.
if [ "${MSM_EVICTION:-0}" = 1 ] && [ -w /sys/module/msm/parameters/enable_eviction ]; then
  echo 1 > /sys/module/msm/parameters/enable_eviction
  echo "options msm enable_eviction=1" > /etc/modprobe.d/90-tlou2-arm-msm.conf
  echo "msm enable_eviction=$(cat /sys/module/msm/parameters/enable_eviction)"
fi
swapon --show
