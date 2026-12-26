#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
# Shared settings. Override any of these from the environment.
set -euo pipefail
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
CONTAINER="${CONTAINER:-shadps4-dev}"
PROJECT_DIR="${PROJECT_DIR:-$(dirname "$REPO_ROOT")}"   # repo lives in PROJECT_DIR/TLOU2-ARM-Launcher
WORK_DIR="${WORK_DIR:-$PROJECT_DIR/work}"
SHADPS4_DIR="${SHADPS4_DIR:-$WORK_DIR/shadPS4}"
SYSROOT_X86_64="${SYSROOT_X86_64:-$WORK_DIR/sysroot-x86_64}"
ORBIS_DIR="${ORBIS_DIR:-$WORK_DIR/orbis}"
FEX_PREFIX="${FEX_PREFIX:-$PROJECT_DIR/opt/fex}"
JOBS="${JOBS:-5}"   # keep low: ThinLTO links need a lot of RAM on 12 GB handhelds
export SYSROOT_X86_64

in_box() { distrobox enter "$CONTAINER" -- "$@"; }
log() { printf '\033[1;32m==>\033[0m %s\n' "$*"; }

# PIDs of running emulators: argv[0] (native) or argv[1] (under FEX) is a shadps4 binary.
# shadPS4 renames its threads (shadPS4:Main), so pgrep -x misses it, and pgrep -f matches shells.
emu_pids() {
  local p a0 a1
  for p in /proc/[0-9]*; do
    { IFS= read -r -d '' a0 && IFS= read -r -d '' a1; } <"$p/cmdline" 2>/dev/null || a1=""
    [ "${a0##*/}" = shadps4 ] || [ "${a1##*/}" = shadps4 ] && echo "${p#/proc/}"
  done
  return 0
}

# on_battery_below <percent>: true when no charger delivers and the battery is at that level or lower. On 2026-12-26 the
# charger had stopped delivering unnoticed, and tests ran on until the console went out.
battery_percent() { cat "${POWER_SUPPLY_DIR:-/sys/class/power_supply}"/battery/capacity 2>/dev/null || echo 100; }
on_battery() { [ "$(cat "${POWER_SUPPLY_DIR:-/sys/class/power_supply}"/battery/status 2>/dev/null)" = Discharging ]; }
on_battery_below() { on_battery && [ "$(battery_percent)" -le "$1" ]; }
