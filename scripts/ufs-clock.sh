#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-or-later
# ufs-clock.sh fix|undo|status
# Keeps the internal storage at its full clock. Linux 7.2 can lock up for good when it changes the clock of a UFS disk
# (Snapdragon 8 Gen 2: Retroid Pocket 6, AYN Odin 2): nothing is written any more, programs stop one after the other, and
# only a hard reset helps. https://lkml.iu.edu/2610.2/01240.html is the repair in the kernel; once the system has it, use undo.
# fix writes one setting now and one small file that repeats it at every start; undo takes both back.
#   pkexec bash ufs-clock.sh fix
set -eu
CONF=/etc/tmpfiles.d/tlou2-ufs-clock.conf
KNOB=$(ls /sys/devices/platform/soc@0/*.ufshc/clkscale_enable 2>/dev/null | head -1)
[ -n "$KNOB" ] || { echo "no UFS storage with this setting"; exit 1; }
case "${1:-status}" in
  fix)  echo "w $KNOB - - - - 0" > "$CONF"; chmod 644 "$CONF"; sync; echo 0 > "$KNOB" ;;
  undo) rm -f "$CONF"; echo 1 > "$KNOB" ;;
  status) ;;
  *) echo "usage: $0 fix|undo|status"; exit 2 ;;
esac
[ "$(cat "$KNOB")" = 0 ] && echo "storage clock: fixed (safe)" || echo "storage clock: changes by itself (can lock up)"
[ -f "$CONF" ] && echo "at every start: yes" || echo "at every start: no"
