#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
# Shared settings. Override any of these from the environment.
set -euo pipefail
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CONTAINER="${CONTAINER:-shadps4-dev}"
WORK_DIR="${WORK_DIR:-$HOME/dev}"
SHADPS4_DIR="${SHADPS4_DIR:-$WORK_DIR/shadPS4}"
SYSROOT_X86_64="${SYSROOT_X86_64:-$WORK_DIR/sysroot-x86_64}"
ORBIS_DIR="${ORBIS_DIR:-$WORK_DIR/tools/orbis}"
JOBS="${JOBS:-5}"   # keep low: ThinLTO links need a lot of RAM on 12 GB handhelds
export SYSROOT_X86_64

in_box() { distrobox enter "$CONTAINER" -- "$@"; }
log() { printf '\033[1;32m==>\033[0m %s\n' "$*"; }
