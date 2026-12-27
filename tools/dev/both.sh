#!/bin/bash
# both.sh: waits until no game runs, then builds and installs the driver and after it the emulator
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}
while pgrep -f '^[^ ]*/shadps4 -g ' >/dev/null; do sleep 3; done; sleep 20
[ -e $XDG_RUNTIME_DIR/tlou2-user-plays ] && { echo "the user plays: nothing built"; exit; }
[ -n "$NODRV" ] || { bash $S/drv.sh; echo "driver rc $?"; tail -n 2 $S/drv.log | cut -c1-200; grep -a "error:" $S/drv.log | head -5; md5sum $HOME/Progetti/TLOU2-ARM/opt/turnip/libvulkan_freedreno.so | cut -c1-12; }
[ -n "$NOEMU" ] || { bash $S/cool.sh > $S/cool.out 2>&1; tail -n 2 $S/cool.out; grep -a "error:" $S/build-rp6.log | head -8 | cut -c1-240; }
