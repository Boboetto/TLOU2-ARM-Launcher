#!/bin/bash
# tra.sh <programs.prg> <name> [workers]: translates every program of the list without the game; S/<name>.bad = the ones that fail, S/<name>.sum
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; cd ~/Progetti/TLOU2-ARM; B=$PWD/opt/shadps4-arm64; X=${BIN:-$B/shadps4}
pgrep -f '^[^ ]*/shadps4 -g ' >/dev/null && { echo "a game runs"; exit 1; }; pgrep -x ninja >/dev/null && { echo "a build runs"; exit 1; }
SHADPS4_TRANSLATE_ALL=$1 SHADPS4_TRANSLATE_PROFILE=$HOME/.local/share/shadPS4/cache/CUSA10249-arm64/profile.bin SHADPS4_TRANSLATE_WORKERS=${3:-3} SHADPS4_TRANSLATE_REPORT=$S/$2.rep LD_LIBRARY_PATH=$B \
 systemd-run --user --scope --quiet --unit=tlou2-tra-$$ -p MemoryMax=4G -p AllowedCPUs=0-5 nice -n 10 $X > $S/$2.bad 2> $S/$2.err &
p=$!; while kill -0 $p 2>/dev/null; do sleep 3; t=$(sort -rn /sys/class/thermal/thermal_zone*/temp 2>/dev/null | head -1); if [ "${t:-0}" -gt 78000 ]; then systemctl --user kill -s STOP tlou2-tra-$$.scope; echo "pause at $t" >> $S/$2.err; sleep 15; systemctl --user kill -s CONT tlou2-tra-$$.scope; fi; done
grep "^type" $S/$2.bad; tail -2 $S/$2.err; grep -v "^type" $S/$2.bad | sed -E 's/^[0-9a-f]+ (0x[0-9a-f]+ )?type ([0-9]), [0-9]+ words: /t\2 /; s/0x[0-9a-f]+/N/g; s/[0-9]{3,}/N/g' | sort | uniq -c | sort -rn | head -${ROWS:-40} | cut -c1-230
