#!/bin/bash
# Compiles every recompiled part to ARM64 objects (run inside the build container), low priority.
# A part is skipped when its object exists or another job holds its .lock.
cd /work/refs/out && mkdir -p ../obj
ls Part*.cpp Module.cpp | xargs -P "${JOBS:-2}" -I{} bash -c "f={}; o=../obj/\${f%.cpp}.o; [ -f \$o ] && exit 0; mkdir \$o.lock 2>/dev/null || exit 0; ulimit -v 7000000; nice -n 15 clang++ -std=c++20 -O1 --target=aarch64-linux-gnu --sysroot=/work/sysroot-aarch64 -mcpu=cortex-a715+nosve+nobf16 -ffp-contract=off -fPIC -I../RecompileX/core/recompiler/include -I. -c \$f -o \$o.tmp 2>../obj/\${f%.cpp}.err && mv \$o.tmp \$o; echo \$(date +%T) \$f rc=\$?; rmdir \$o.lock"
