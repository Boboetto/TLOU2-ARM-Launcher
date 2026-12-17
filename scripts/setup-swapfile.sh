#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
# Adds a disk swap file below ZRAM so heavy games slow down instead of being OOM-killed.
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

# ZRAM-friendly VM settings
cat > /etc/sysctl.d/90-tlou2-arm-memory.conf <<'SYSCTL'
vm.swappiness = 150
vm.page-cluster = 0
vm.watermark_scale_factor = 125
SYSCTL
sysctl -q --system
swapon --show
