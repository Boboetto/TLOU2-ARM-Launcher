#!/usr/bin/env bash
# Runs safe-run.sh as its own transient user service, so the watchdog survives whatever
# happens to the shell that started it (it keeps watching and stopping the game). The
# shadPS4 config tweak for the test is applied here and always restored when the unit ends.
# VALIDATION=1 (env) turns the Vulkan validation layer on for this run (slow), VALIDATION=2
# its synchronization checks instead of the core checks; pass
# VK_ADD_LAYER_PATH=<dir> too when the layer is not installed on the host.
# Usage: run-test-detached.sh <readbacks_mode> <seconds> [VAR=value ...]
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
mode="$1"; secs="$2"; shift 2
# Two games at once run the console out of memory. The process renames itself, so match its
# command line, not its name.
if pgrep -f '^[^ ]*/shadps4 -g ' >/dev/null; then
  echo "a game test is already running" >&2; exit 1
fi
unit="tlou2-test-$(date +%H%M%S)"
cfg="$HOME/.local/share/shadPS4/config.json"
backup="$HOME/Progetti/TLOU2-ARM/logs/config.json.before-$unit"
cp "$cfg" "$backup"
envs=(); for kv in "$@"; do envs+=(--setenv="$kv"); done
systemd-run --user --quiet --collect --unit="$unit" --setenv=HOME="$HOME" \
  --setenv=XDG_RUNTIME_DIR="$XDG_RUNTIME_DIR" --setenv=WAYLAND_DISPLAY="${WAYLAND_DISPLAY:-wayland-0}" \
  --setenv=DISPLAY="${DISPLAY:-}" "${envs[@]}" \
  bash -c "sed -i 's/\"readbacks_mode\": [0-9]/\"readbacks_mode\": $mode/' '$cfg';
           [ '${VALIDATION:-0}' != 0 ] && sed -i 's/\"vkvalidation_enabled\": false/\"vkvalidation_enabled\": true/' '$cfg';
           [ '${VALIDATION:-0}' = 2 ] && sed -i 's/\"vkvalidation_sync_enabled\": false/\"vkvalidation_sync_enabled\": true/; s/\"vkvalidation_core_enabled\": true/\"vkvalidation_core_enabled\": false/' '$cfg';
           '$here/safe-run.sh' /run/media/armada/FF4Y7/Games/CUSA10249 $secs; rc=\$?;
           cp '$backup' '$cfg'; exit \$rc"
echo "$unit"
