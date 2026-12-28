#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
# Undoes every system-level change made by setup-swapfile.sh. Usage: sudo scripts/revert-system.sh
set -uo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
# the service puts back the values it changed when it stops
systemctl disable --now tlou2-memory.service 2>/dev/null
rm -rf /etc/tlou2-arm /etc/systemd/system/tlou2-memory.service
systemctl daemon-reload
FILE=/var/swap/swapfile
swapoff "$FILE" 2>/dev/null
sed -i "\|^$FILE |d" /etc/fstab
rm -f "$FILE"
[ -d /var/swap ] && { btrfs subvolume delete /var/swap 2>/dev/null || rmdir /var/swap 2>/dev/null; }
rm -f /etc/sysctl.d/90-tlou2-arm-memory.conf /etc/modprobe.d/90-tlou2-arm-msm.conf
[ -w /sys/module/msm/parameters/enable_eviction ] && echo 0 > /sys/module/msm/parameters/enable_eviction
rm -f /etc/modules-load.d/90-tlou2-arm-dmaheap.conf /etc/udev/rules.d/90-tlou2-arm-dmaheap.rules
udevadm control --reload
modprobe -r system_heap 2>/dev/null   # stays loaded if in use; gone after a reboot anyway
sysctl -q --system || true
echo "System settings restored (defaults apply fully after a reboot)."
