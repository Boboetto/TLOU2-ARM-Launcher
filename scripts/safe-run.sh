#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
# Run the game for a bounded test without being able to freeze the handheld.
#
# Usage: safe-run.sh <game-dir> [seconds] [-- extra shadps4 args]
#
# Guards:
#  - refuses to start while a build or another emulator instance is running;
#  - the game runs in its own systemd scope with a hard RAM/swap cap, so the kernel
#    kills the game (not the desktop) if it runs away;
#  - a watchdog stops it when free RAM stays low, at the first GPU hang reported by the
#    kernel (msm "hangcheck detected gpu lockup"), and at the time limit; SIGTERM first
#    (shadPS4 then saves its caches), SIGKILL if it has not exited 20 s later;
#  - on exit it waits until every FEX process is gone and RAM has come back.
# Tunables (env): GAME_MEM_MAX, GAME_MEM_HIGH, GAME_SWAP_MAX, MIN_AVAIL_MB, STOP_ON_GPU_HANG.
source "$(dirname "$0")/common.sh"

GAME_DIR="${1:?usage: safe-run.sh <game-dir> [seconds] [-- extra args]}"; shift
LIMIT="${1:-600}"; [ $# -gt 0 ] && shift
[ "${1:-}" = "--" ] && shift
GAME_MEM_HIGH="${GAME_MEM_HIGH:-8G}"
GAME_MEM_MAX="${GAME_MEM_MAX:-8704M}"
GAME_SWAP_MAX="${GAME_SWAP_MAX:-3G}"
MIN_AVAIL_MB="${MIN_AVAIL_MB:-500}"
STOP_ON_GPU_HANG="${STOP_ON_GPU_HANG:-1}"
SHADPS4_BIN="${SHADPS4_BIN:-$SHADPS4_DIR/build-x86_64/shadps4}"
FEX_BIN="${FEX_BIN:-$FEX_PREFIX/bin/FEX}"
LOG_DIR="${LOG_DIR:-$PROJECT_DIR/logs}"
mkdir -p "$LOG_DIR"
STAMP="$(date +%Y%m%d-%H%M%S)"
MEMLOG="$LOG_DIR/run-$STAMP.mem.log"
OUTLOG="$LOG_DIR/run-$STAMP.out.log"
UNIT="tlou2-game-$STAMP"

busy() {
  pgrep -f "build-x86_64/shadps4" >/dev/null && { echo "emulator already running"; return 0; }
  pgrep -x "ninja|ld.lld|clang\+\+|clang|cc1plus" >/dev/null && { echo "a build is running"; return 0; }
  return 1
}
if why="$(busy)"; then echo "safe-run: refusing to start: $why" >&2; exit 2; fi
avail() { awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo; }
if [ "$(avail)" -lt 4000 ]; then
  echo "safe-run: only $(avail) MiB available, close something first" >&2; exit 2
fi

log "Starting $UNIT (limit ${LIMIT}s, RAM cap $GAME_MEM_MAX + swap $GAME_SWAP_MAX); logs in $LOG_DIR"
START_TS="$(date '+%Y-%m-%d %H:%M:%S')"
cd "$HOME/.local/share/shadPS4"
systemd-run --user --scope --quiet --unit="$UNIT" \
  -p MemoryHigh="$GAME_MEM_HIGH" -p MemoryMax="$GAME_MEM_MAX" -p MemorySwapMax="$GAME_SWAP_MAX" \
  env FEX_ROOTFS="${FEX_ROOTFS:-/usr/share/guestos/fex-mesa}" FEX_X87REDUCEDPRECISION=1 FEX_MULTIBLOCK=0 \
  "$FEX_BIN" "$SHADPS4_BIN" -g "$GAME_DIR" "$@" >"$OUTLOG" 2>&1 &
LAUNCH=$!

stop_game() {
  echo "$(date +%T) WATCHDOG: $1" | tee -a "$MEMLOG"
  systemctl --user kill --signal=TERM "$UNIT.scope" 2>/dev/null
  for _ in $(seq 20); do kill -0 $LAUNCH 2>/dev/null || return 0; sleep 1; done
  echo "$(date +%T) WATCHDOG: still alive, SIGKILL" | tee -a "$MEMLOG"
  systemctl --user kill --signal=KILL "$UNIT.scope" 2>/dev/null
}
trap 'stop_game "interrupted"; exit 130' INT TERM

low=0; t0=$SECONDS; reason=""
while kill -0 $LAUNCH 2>/dev/null; do
  sleep 3
  A=$(avail); SW=$(free -m | awk '/Swap/{print $3}')
  echo "$(date +%T) avail=$A swap=$SW scope=$(( $(systemctl --user show -p MemoryCurrent --value "$UNIT.scope" 2>/dev/null || echo 0) / 1048576 ))M" >>"$MEMLOG"
  if [ "$A" -lt "$MIN_AVAIL_MB" ]; then low=$((low+1)); else low=0; fi
  if [ $low -ge 2 ]; then reason="low memory (${A} MiB available)"; break; fi
  if [ "$STOP_ON_GPU_HANG" = 1 ] && journalctl -k --since "$START_TS" --no-pager -q 2>/dev/null | grep -q "hangcheck detected gpu lockup"; then
    reason="GPU hang reported by the kernel"; break
  fi
  if [ $((SECONDS - t0)) -ge "$LIMIT" ]; then reason="time limit ${LIMIT}s"; break; fi
done
[ -n "$reason" ] && stop_game "$reason"
wait $LAUNCH 2>/dev/null || true

# Make sure nothing of the game is left before anything else (like a build) starts.
for _ in $(seq 30); do pgrep -f "build-x86_64/shadps4" >/dev/null || break; sleep 1; done
pkill -KILL -f "build-x86_64/shadps4" 2>/dev/null || true
for _ in $(seq 30); do [ "$(avail)" -ge 4000 ] && break; sleep 1; done
log "Done: ${reason:-game exited by itself}. $(avail) MiB available."
journalctl -k --since "$START_TS" --no-pager -q 2>/dev/null | grep -cE "hangcheck detected" | xargs -I{} echo "GPU hangs during run: {}" || true
echo "memory log: $MEMLOG"; echo "output: $OUTLOG"; echo "shadPS4 log: $HOME/.local/share/shadPS4/log/shad_log.txt"
