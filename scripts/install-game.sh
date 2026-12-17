#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
# Usage: install-game.sh <your-game.pkg> <destination-dir>
# Unpacks a PKG you dumped from your own console into a folder shadPS4 can boot
# (eboot.bin + sce_sys/). This project ships no game data.
source "$(dirname "$0")/common.sh"
PKG="${1:?Usage: $0 <game.pkg> <destination-dir>}"
DEST="${2:?Usage: $0 <game.pkg> <destination-dir>}"
UTIL="$ORBIS_DIR/target/release/orbis-pkg-util"
[ -x "$UTIL" ] || "$REPO_ROOT/scripts/build-orbis.sh"

"$UTIL" info "$PKG"
need=$(stat -c %s "$PKG")
avail=$(( $(df --output=avail -B1 "$(dirname "$DEST")" | tail -1) ))
if [ "$avail" -lt "$need" ]; then
  echo "Not enough space: need $((need/1024/1024/1024)) GiB, have $((avail/1024/1024/1024)) GiB" >&2
  exit 1
fi
"$UTIL" extract -o "$DEST" "$PKG"
[ -f "$DEST/eboot.bin" ] && [ -f "$DEST/sce_sys/param.sfo" ] || { echo "Extraction incomplete: eboot.bin or sce_sys/param.sfo missing" >&2; exit 1; }
log "Installed to $DEST"
