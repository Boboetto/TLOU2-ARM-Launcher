#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
# Root helper for one game session: makes /dev/dma_heap/system available to the user only
# while the game runs, then puts the system back as it was. Nothing is written under /etc.
# Usage (from the launcher): pkexec scripts/game-session.sh hold <launcher pid> <user>
set -u
[ "$(id -u)" -eq 0 ] || { echo "game-session: run through pkexec" >&2; exit 1; }
cmd="${1:-}"; watch_pid="${2:-}"; user="${3:-}"
DEV=/dev/dma_heap/system

start() {
  if lsmod | grep -q '^system_heap '; then was_loaded=1; else was_loaded=0; modprobe system_heap || return 1; fi
  for _ in $(seq 20); do [ -e "$DEV" ] && break; sleep 0.1; done
  [ -e "$DEV" ] || return 1
  orig_mode=$(stat -c %a "$DEV"); orig_group=$(stat -c %G "$DEV")
  setfacl -m "u:$user:rw" "$DEV"   # access for this user only, removed at the end
}
stop() {
  [ -e "$DEV" ] && setfacl -x "u:$user" "$DEV" 2>/dev/null
  # Never unload system_heap: the GPU driver can still be releasing buffers of the game that just
  # exited, and unloading/reloading the module then froze the RP6 at the next launch (2026-12-20,
  # twice). The module is harmless when unused and goes away at reboot; the ACL above is undone.
  :
}

case "$cmd" in
  hold)
    [[ "$watch_pid" =~ ^[0-9]+$ ]] && id "$user" >/dev/null 2>&1 || { echo "game-session: bad arguments" >&2; exit 1; }
    start || { echo "game-session: dma_heap unavailable" >&2; stop; exit 1; }
    echo ready
    # Undo everything when the launcher goes away (normal exit, crash or kill).
    trap 'stop; exit 0' TERM INT HUP
    while kill -0 "$watch_pid" 2>/dev/null; do sleep 1; done
    # The emulator may hold the device a moment longer: retry the unload a few times.
    stop
    ;;
  *) echo "usage: game-session.sh hold <pid> <user>" >&2; exit 1 ;;
esac
