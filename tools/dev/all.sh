#!/bin/bash
# all.sh: when no game runs any more: a copy of the installed emulator, then the guest library and the emulator are built and installed
R=$HOME/Progetti/TLOU2-ARM; S=$R/work/s; cd $R
while pgrep -f '^[^ ]*/shadps4 -g ' >/dev/null; do sleep 3; done; echo "game over $(date +%T)"; sleep 45
pgrep -f '^[^ ]*/shadps4 -g ' >/dev/null && { echo "a new game runs"; exit; }
[ -e work/keep/shadps4-27dic-0912 ] || cp opt/shadps4-arm64/shadps4 work/keep/shadps4-27dic-0912
[ -e work/keep/libshadguestcpu-27dic-0858.so ] || cp opt/shadps4-arm64/libshadguestcpu.so work/keep/libshadguestcpu-27dic-0858.so
bash TLOU2-ARM-Launcher/scripts/build-guestcpu.sh > $S/guestcpu.log 2>&1 || { echo "guest library failed"; grep -a "error" $S/guestcpu.log | head; exit 1; }
echo "guest library built $(date +%T)"
bash $S/cool.sh > $S/cool.out 2>&1; tail -n 2 $S/cool.out; grep -a "error:" $S/build-rp6.log | head -12 | cut -c1-260
# both or none: they belong together
grep -q "build installed" $S/cool.out && ! pgrep -f '^[^ ]*/shadps4 -g ' >/dev/null && cp work/fex-src/build-guestcpu/libshadguestcpu.so opt/shadps4-arm64/libshadguestcpu.so.new && mv opt/shadps4-arm64/libshadguestcpu.so.new opt/shadps4-arm64/libshadguestcpu.so && echo "both installed $(date +%T)"
