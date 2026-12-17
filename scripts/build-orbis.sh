#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
# Builds orbis-pkg-util (https://github.com/videobitva/orbis, MIT/Apache-2.0), used to unpack PKG files.
source "$(dirname "$0")/common.sh"
[ -d "$ORBIS_DIR/.git" ] || git clone --depth 1 https://github.com/videobitva/orbis.git "$ORBIS_DIR"
cd "$ORBIS_DIR"
in_box cargo build --release --locked -p orbis-pkg-util --features cli
log "Built $ORBIS_DIR/target/release/orbis-pkg-util"
