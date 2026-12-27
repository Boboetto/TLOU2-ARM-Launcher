#!/bin/bash
# stop.sh: ends my own test scripts (long/two/t/heat/seawatch) and their children, and my game scope if it still runs
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}
P=$(pgrep -f "^(bash $S/(long|two|t|heat|seawatch|bt|ab)\.sh|python3 -I $S/heat\.py)"); C=; for p in $P; do C="$C $(pgrep -P $p)"; done
kill $P $C 2>/dev/null; sleep 1
for u in $(systemctl --user list-units 'tlou2-game-*' --no-legend --plain | awk '{print $1}'); do systemctl --user kill --signal=TERM $u; done; sleep 3
armada-power profile balanced >/dev/null 2>&1; pgrep -af '^[^ ]*/shadps4 -g ' || echo "no game running"
