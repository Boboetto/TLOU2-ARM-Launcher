#!/bin/bash
# hotbuild.sh use|loose: the hot functions of the game (Hot*.cpp), counting themselves or built by the counts (game.profdata); one core, lowest priority, rests above 72 degrees; can be started again
M=$1; G=/work/rtest/out-checks/work; cd ~/tlou2-build/rtest/out-checks/work/pgo; mkdir -p $M
F="-std=c++20 -O2 -w -fdeclspec -mcpu=cortex-a715+nosve+nobf16 -ffp-contract=off -fno-math-errno -fno-strict-aliasing -fPIC -fvisibility=hidden -fno-exceptions -fno-stack-protector -DRX_DIRECT_TABLE -DRX_TRAP_UNALIGNED -DRX_FIXED_BASE=0x400000ull -I/work/rtest/recompiler/tool/include -I$G/game"
F="$F -fprofile-use=game.profdata -Wno-profile-instr-unprofiled -Wno-profile-instr-out-of-date"; [ $M = loose ] && F="$F -DRX_RELAXED_MEMORY"
for c in Hot*.cpp; do o=$M/${c%.cpp}.o; [ -e $o ] && continue
 while [ "$(sort -rn /sys/class/thermal/thermal_zone*/temp | head -1)" -gt 72000 ]; do sleep 5; done
 t=$(date +%s); podman exec -w $G/pgo tlou2-build taskset -c 0 nice -n 19 clang++ --target=aarch64-linux-gnu --sysroot=/work/sysroot-aarch64 $F -c $c -o $o.new </dev/null && mv $o.new $o && echo "$c $(( $(date +%s)-t )) s $(stat -c %s $o) $(sort -rn /sys/class/thermal/thermal_zone*/temp | head -1)"
done; echo "all done"
