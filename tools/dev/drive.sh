#!/bin/bash
# drive.sh <out.jpg> <step>...: plays steps (see SHADPS4_PRESS_FILE, "lup+lright4:3000") in the running test and puts the pictures taken meanwhile on one sheet
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; o=$1; shift; pgrep -f '^[^ ]*/shadps4 -g ' >/dev/null || { echo "no game"; exit 1; }
t=0; : > $S/press.n; for s in "$@"; do n=${s%%:*}; m=500; [ "$n" != "$s" ] && m=${s##*:}; echo "$n $m" >> $S/press.n; t=$((t+m)); done; touch /var/tmp/drive.t; mv $S/press.n $S/press
sleep $(awk "BEGIN{print $t/1000+${AFTER:-1}}"); p=$(find ~/.local/share/shadPS4/screenshots -name '*game*' -newer /var/tmp/drive.t | sort | tail -${LAST:-6}); [ -n "$p" ] && magick montage $p -resize 640x360 -geometry +2+2 -tile 3x $o; echo "$(echo "$p" | wc -l) pictures until $(date +%T)"
