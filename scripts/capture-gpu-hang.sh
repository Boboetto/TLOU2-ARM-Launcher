#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
# Waits for the next GPU crash dump (devcoredump) and saves it to logs/gpu-hang.devcore.
# Needs root: run as  sudo scripts/capture-gpu-hang.sh   (Ctrl+C to stop). Changes nothing.
set -e
OUT="$(cd "$(dirname "$0")/../.." && pwd)/logs/gpu-hang.devcore"
OWNER="${SUDO_USER:-$(id -un)}"
for d in /sys/class/devcoredump/devcd*/data; do [ -e "$d" ] && echo 1 > "$d"; done 2>/dev/null || true
echo "Waiting for a GPU crash dump..."
until ls /sys/class/devcoredump/devcd*/data >/dev/null 2>&1; do sleep 1; done
sleep 2
cat "$(ls /sys/class/devcoredump/devcd*/data | head -1)" > "$OUT"
chown "$OWNER": "$OUT"
echo "Saved $OUT ($(stat -c %s "$OUT") bytes)"
