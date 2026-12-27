#!/bin/bash
# emupgo.sh gen|use: sets the emulator's build to count itself, or to be optimised by work/pgo/emu.profdata, and builds it (no game may run)
R=$HOME/Progetti/TLOU2-ARM; S=$R/work/s; cd $R; [ "$1" = gen ] && V=generate || V=$R/work/pgo/${2:-emu}.profdata
[ $V = generate ] || [ -e $V ] || { echo "no $V"; exit 1; }
[ $V = generate ] && cp opt/shadps4-arm64/shadps4 work/keep/shadps4-before-pgo
distrobox enter shadps4-dev -- cmake -S $R/work/shadPS4 -B $R/work/shadPS4/build-arm64 -DSHADPS4_PGO=$V </dev/null > $S/emupgo.cmake 2>&1 || { tail -5 $S/emupgo.cmake; exit 1; }
NODRV=1 bash $S/both.sh
