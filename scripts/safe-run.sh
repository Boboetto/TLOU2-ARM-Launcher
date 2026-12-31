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
#  - without a charger it does not start, and stops, at BATTERY_MIN percent (25; 0 switches it off);
# Tunables (env): BATTERY_MIN, GAME_MEM_MAX, GAME_MEM_HIGH, GAME_SWAP_MAX, MIN_FREE_MB, STOP_ON_GPU_HANG.
source "$(dirname "$0")/common.sh"

GAME_DIR="${1:?usage: safe-run.sh <game-dir> [seconds] [-- extra args]}"; shift
LIMIT="${1:-600}"; [ $# -gt 0 ] && shift
[ "${1:-}" = "--" ] && shift
GAME_MEM_HIGH="${GAME_MEM_HIGH:-8G}"
GAME_MEM_MAX="${GAME_MEM_MAX:-8704M}"
GAME_SWAP_MAX="${GAME_SWAP_MAX:-3G}"
# MemFree, not MemAvailable: that one leaves out a reserve of about 1.1 GB, so it told the game to stop before the kernel
# had begun to use the compressed swap (it does below about 700 MB free).
MIN_FREE_MB="${MIN_FREE_MB:-500}"
# While the game loads, most of the memory holds files it just read: the kernel hands that out again at once. As long as
# PLENTY_MB are available, only LEAST_FREE_MB have to be free. (Two starts of 2026-12-26 were stopped with 3 GB available.)
PLENTY_MB="${PLENTY_MB:-2000}"
LEAST_FREE_MB="${LEAST_FREE_MB:-200}"
# With less available, but at least FILES_MB of files in memory, which the kernel can drop at once, WITH_FILES_FREE_MB
# have to be free: a run in the town was stopped on 2026-12-27 with 1.5 GB of such files. (The kernel's own floor: 255 MB.)
FILES_MB="${FILES_MB:-1000}"
WITH_FILES_FREE_MB="${WITH_FILES_FREE_MB:-330}"
STOP_ON_GPU_HANG="${STOP_ON_GPU_HANG:-1}"
BATTERY_MIN="${BATTERY_MIN:-25}"
SHADPS4_BIN="${SHADPS4_BIN:-$SHADPS4_DIR/build-x86_64/shadps4}"
FEX_BIN="${FEX_BIN:-$FEX_PREFIX/bin/FEX}"
LOG_DIR="${LOG_DIR:-$PROJECT_DIR/logs}"
mkdir -p "$LOG_DIR"
STAMP="$(date +%Y%m%d-%H%M%S)"
MEMLOG="$LOG_DIR/run-$STAMP.mem.log"
OUTLOG="$LOG_DIR/run-$STAMP.out.log"
UNIT="tlou2-game-$STAMP"

busy() {
  [ -n "$(emu_pids)" ] && { echo "emulator already running"; return 0; }
  pgrep -x "ninja|ld.lld|clang\+\+|clang|cc1plus" >/dev/null && { echo "a build is running"; return 0; }
  return 1
}
# One run at a time, from here to the end of this script: a check alone lets two runs through that both wait for the
# cooldown below (two games at once on 2026-12-23).
exec 9>"${XDG_RUNTIME_DIR:-/tmp}/tlou2-safe-run.lock"
flock -n 9 || { echo "safe-run: refusing to start: another run has not ended yet" >&2; exit 2; }
if why="$(busy)"; then echo "safe-run: refusing to start: $why" >&2; exit 2; fi
# The console froze on 2026-12-23 in a boot with ten GPU resets; no cause was found. After a reset the game may
# start again once the GPU has had MIN_AFTER_RESET_S of rest and draws a small test without another reset. From the
# third reset of a boot on, only a restart of the console helps.
if [ "${ALLOW_AFTER_GPU_RESET:-0}" != 1 ]; then
  gpu_resets() { journalctl -b -k --no-pager -q -o short-unix 2>/dev/null | grep 'hangcheck recover' || true; }
  before="$(gpu_resets | grep -c . || true)"
  if [ "${before:-0}" -ge "${MAX_GPU_RESETS:-3}" ]; then
    echo "safe-run: refusing to start: the GPU was reset $before times since the console started; restart the console" >&2; exit 2
  fi
  if [ "${before:-0}" -gt 0 ]; then
    last="$(gpu_resets | tail -1 | cut -d. -f1)"; rest=$(( ${MIN_AFTER_RESET_S:-300} - ( $(date +%s) - last ) ))
    [ "$rest" -gt 0 ] && { echo "safe-run: the GPU was reset, resting ${rest}s" >&2; sleep "$rest"; }
    checked="${XDG_RUNTIME_DIR:-/tmp}/tlou2-gpu-checked"
    if [ "$(cat "$checked" 2>/dev/null)" != "$last" ]; then
      if ! timeout 30 vkcube --c "${GPU_TEST_FRAMES:-300}" --suppress_popups >/dev/null 2>&1 || [ "$(gpu_resets | grep -c .)" != "$before" ]; then
        echo "safe-run: refusing to start: the GPU does not pass a small test after its reset; restart the console" >&2; exit 2
      fi
      echo "$last" > "$checked"; echo "safe-run: the GPU passes a small test after its reset" >&2
    fi
  fi
fi
if on_battery; then
  if on_battery_below "$BATTERY_MIN"; then
    echo "safe-run: refusing to start: no charger, battery at $(battery_percent) %" >&2; exit 2
  fi
  echo "safe-run: running on battery, $(battery_percent) %" >&2
fi
avail() { awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo; }
free_mb() { awk '/MemFree/{print int($2/1024); exit}' /proc/meminfo; }
files_mb() { awk '/^(Active|Inactive)\(file\)/{n+=$2} /^Dirty/{n-=$2} END{print int(n/1024)}' /proc/meminfo; }
least_free() { # <MB available>
  if [ "$1" -ge "$PLENTY_MB" ]; then echo "$LEAST_FREE_MB"
  elif [ "$(files_mb)" -ge "$FILES_MB" ]; then echo "$WITH_FILES_FREE_MB"
  else echo "$MIN_FREE_MB"; fi
}
SLICES="/sys/fs/cgroup/user.slice/user-$(id -u).slice/user@$(id -u).service"
# squeeze <cgroup> <MB>: moves memory that lies idle there into compressed swap; it comes back by itself when used.
squeeze() { [ -w "$1/memory.reclaim" ] && { echo "$2M swappiness=max" | timeout 10 tee "$1/memory.reclaim"; } >/dev/null 2>&1; }
# Give the kernel and GPU driver time to release the previous run's memory before a new one.
COOLDOWN_S="${COOLDOWN_S:-45}"
if [ -f "$LOG_DIR/.last-game-end" ]; then
  wait_s=$(( COOLDOWN_S - ( $(date +%s) - $(stat -c %Y "$LOG_DIR/.last-game-end") ) ))
  [ "$wait_s" -gt 0 ] && { echo "safe-run: cooldown ${wait_s}s after the previous run" >&2; sleep "$wait_s"; }
fi
if why="$(busy)"; then echo "safe-run: refusing to start: $why" >&2; exit 2; fi # once more, after the wait
if [ "$(avail)" -lt 4000 ]; then
  echo "safe-run: only $(avail) MiB available, close something first" >&2; exit 2
fi

# FEX_BIN=none: a native ARM64 shadPS4 (guest code runs in its embedded FEX), with its
# libshadguestcpu.so next to the binary.
if [ "$FEX_BIN" = none ]; then
  RUNNER=(env LD_LIBRARY_PATH="$(dirname "$SHADPS4_BIN")${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}")
else
  RUNNER=("$FEX_BIN")
fi

# dma-heap guest memory: enable /dev/dma_heap/system for this session only (one pkexec prompt);
# game-session.sh undoes it when this script exits, however it exits.
if [ "${SHADPS4_DMAHEAP:-0}" = 1 ] && [ ! -w /dev/dma_heap/system ]; then
  coproc SESSION { pkexec "$(cd "$(dirname "$0")" && pwd)/game-session.sh" hold $$ "$(id -un)"; }
  read -r -t 60 ready <&"${SESSION[0]}" || ready=""
  [ "$ready" = ready ] || { echo "safe-run: dma_heap session not available, running without it" >&2; export SHADPS4_DMAHEAP=0; }
fi

log "Starting $UNIT (limit ${LIMIT}s, RAM cap $GAME_MEM_MAX + swap $GAME_SWAP_MAX); logs in $LOG_DIR"
# SQUEEZE_MB: in Game Mode Steam lies idle behind the game, with much more memory than a desktop.
squeezed=(); for part in app session background; do squeeze "$SLICES/$part.slice" "${SQUEEZE_MB:-300}" & squeezed+=($!); done
wait "${squeezed[@]}" || true
START_TS="$(date '+%Y-%m-%d %H:%M:%S')"
cd "$HOME/.local/share/shadPS4"
systemd-run --user --scope --quiet --unit="$UNIT" \
  -p MemoryHigh="$GAME_MEM_HIGH" -p MemoryMax="$GAME_MEM_MAX" -p MemorySwapMax="$GAME_SWAP_MAX" \
  env FEX_ROOTFS="${FEX_ROOTFS:-/usr/share/guestos/fex-mesa}" FEX_X87REDUCEDPRECISION=1 FEX_MULTIBLOCK=0 \
  ${RUNNER[@]+"${RUNNER[@]}"} "$SHADPS4_BIN" -g "$GAME_DIR" ${SHADPS4_FULLSCREEN:+--fullscreen "$SHADPS4_FULLSCREEN"} "$@" >"$OUTLOG" 2>&1 9>&- &
LAUNCH=$!

stop_game() {
  echo "$(date +%T) WATCHDOG: $1" | tee -a "$MEMLOG"
  case "$1" in
    low\ memory*) # no time for a clean exit
      systemctl --user kill --signal=KILL "$UNIT.scope" 2>/dev/null; return 0 ;;
  esac
  systemctl --user kill --signal=TERM "$UNIT.scope" 2>/dev/null
  for _ in $(seq 20); do kill -0 $LAUNCH 2>/dev/null || return 0; sleep 1; done
  echo "$(date +%T) WATCHDOG: still alive, SIGKILL" | tee -a "$MEMLOG"
  systemctl --user kill --signal=KILL "$UNIT.scope" 2>/dev/null
}
trap 'stop_game "interrupted"; touch "$LOG_DIR/.last-game-end"; exit 130' INT TERM
trap 'touch "$LOG_DIR/.last-game-end"' EXIT

# Per-process split: anonymous RAM, shared (guest memfd backing) and GPU buffer objects.
proc_mem() {
  local pid; pid=$(emu_pids | head -1); [ -n "$pid" ] || return 0
  awk '/^RssAnon/{a=$2} /^RssShmem/{s=$2} END{printf "anon=%dM shmem=%dM ", a/1024, s/1024}' "/proc/$pid/status" 2>/dev/null
  # dma-heap guest memory is not charged to the scope's memory cap: show it separately.
  # One awk over all fdinfo files (thousands of dma-buf fds: one process per file took ~20 s,
  # during which the memory checks stalled). drm fdinfo repeats per fd of the same client:
  # count each client id once.
  timeout 5 awk '
    FNR==1 {size=0; heap=0; id=""}
    /^size:/ {size=$2}
    /^exp_name:.*system/ {heap=1}
    /^drm-client-id:/ {id=$2}
    /^drm-(total|resident)-memory:/ && id!="" && !((id SUBSEP $1) in seen) {
      seen[id SUBSEP $1]=1; v=$2; u=$3
      if (u=="KiB") v/=1024; else if (u=="GiB") v*=1024; else if (u=="") v/=1048576
      g[$1]+=v
    }
    ENDFILE {if (heap) dh+=size}
    END {
      if (dh) printf "dmaheap=%dM ", dh/1048576
      for (k in g) {n=k; sub(/^drm-/,"",n); sub(/-memory.*/,"",n); printf "gpu_%s=%dM ", n, g[k]}
    }' /proc/$pid/fdinfo/* 2>/dev/null
}
low=0; t0=$SECONDS; reason=""
set +eu # a reading that fails must never end the guard while the game runs
# There while somebody plays in a run that began as a test: it must not be ended by a time limit then.
USER_PLAYS="${XDG_RUNTIME_DIR:-/tmp}/tlou2-user-plays"; rm -f "$USER_PLAYS"
while kill -0 $LAUNCH 2>/dev/null; do
  # Fast check every 0.5 s: dma-heap and GPU memory escape the cgroup cap, so a sudden spike
  # must stop the game before the kernel runs out of memory.
  crit=0
  for _ in 1 2 3 4 5 6; do
    sleep 0.5
    A=$(avail)
    F=$(free_mb); if [ "$F" -lt "$(least_free "$A")" ]; then crit=1; break; fi
  done
  if [ $crit = 1 ]; then reason="low memory (${F} MiB free, ${A} available, $(files_mb) of files)"; break; fi
  A=$(avail); F=$(free_mb); SW=$(free -m | awk '/Swap/{print $3}')
  SC=$(systemctl --user show -p MemoryCurrent --value "$UNIT.scope" 2>/dev/null); [[ "$SC" =~ ^[0-9]+$ ]] || SC=0
  PM="$(proc_mem || true)"; ANON="${PM#*anon=}"; ANON="${ANON%%M*}"; [[ "$ANON" =~ ^[0-9]+$ ]] || ANON=0
  echo "$(date +%T) avail=$A free=$F files=$(files_mb) swap=$SW scope=$((SC / 1048576))M $PM" >>"$MEMLOG"
  # Getting tight: idle memory of the game itself goes to compressed swap in small steps, before the kernel has to
  # hurry. Earlier and in larger steps while much of it is still there: a level that loads takes 600 MB in 4 s.
  step=0
  if [ "$A" -lt "${SQUEEZE_BELOW_MB:-900}" ]; then step=64
  elif [ "$A" -lt "${SQUEEZE_EARLY_MB:-1900}" ] && [ "$ANON" -gt 800 ]; then step=128; fi
  if [ $step -gt 0 ] && ! kill -0 "${squeezing:-}" 2>/dev/null; then
    scope="$(systemctl --user show -p ControlGroup --value "$UNIT.scope" 2>/dev/null)"
    [ -n "$scope" ] && { squeeze "/sys/fs/cgroup$scope" $step & squeezing=$!; } || true
  fi
  if [ "$F" -lt $(($(least_free "$A") + 100)) ]; then low=$((low+1)); else low=0; fi
  if [ $low -ge 2 ]; then reason="low memory (${F} MiB free, ${A} available)"; break; fi
  if [ "$STOP_ON_GPU_HANG" = 1 ] && journalctl -k --since "$START_TS" --no-pager -q 2>/dev/null | grep -q "hangcheck detected gpu lockup"; then
    reason="GPU hang reported by the kernel"; break
  fi
  if [ ! -e "$USER_PLAYS" ] && grep -aqm1 '\[user\] plays now' "$OUTLOG"; then
    touch "$USER_PLAYS"; LIMIT=86400
    echo "$(date +%T) the user plays: no time limit" >>"$MEMLOG"
  fi
  if [ ! -e "$USER_PLAYS" ] && on_battery_below "$BATTERY_MIN"; then
    reason="no charger, battery at $(battery_percent) %"; break
  fi
  if [ $((SECONDS - t0)) -ge "$LIMIT" ]; then
    reason="time limit ${LIMIT}s"
    # Thread stacks of the still-running game (shows where a stuck run is waiting); read-only.
    pid=$(emu_pids | head -1)
    if [ -n "$pid" ] && command -v eu-stack >/dev/null; then
      timeout 60 eu-stack -p "$pid" >"${MEMLOG%.mem.log}.stacks.txt" 2>&1 || true
    fi
    break
  fi
done
[ -n "$reason" ] && stop_game "$reason"
rm -f "$USER_PLAYS"
wait $LAUNCH 2>/dev/null || true

# Make sure nothing of the game is left before anything else (like a build) starts.
for _ in $(seq 30); do [ -z "$(emu_pids)" ] && break; sleep 1; done
pkill -KILL -f "build-x86_64/shadps4" 2>/dev/null || true
for _ in $(seq 30); do [ "$(avail)" -ge 4000 ] && break; sleep 1; done
log "Done: ${reason:-game exited by itself}. $(avail) MiB available."
journalctl -k --since "$START_TS" --no-pager -q 2>/dev/null | grep -cE "hangcheck detected" | xargs -I{} echo "GPU hangs during run: {}" || true
echo "memory log: $MEMLOG"; echo "output: $OUTLOG"; echo "shadPS4 log: $HOME/.local/share/shadPS4/log/shad_log.txt"
