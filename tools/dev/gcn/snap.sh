#!/bin/bash
# snap.sh: builds the snap tool (in the container) from the sources in shadPS4
cd "$(dirname "$0")"; R=../../shadPS4/src; C=$R/video_core/cpu_shaders
F="-std=c++23 -O3 -mcpu=native -ffp-contract=off -fno-math-errno -fno-trapping-math -fno-strict-aliasing -Wno-pass-failed -I$C -I$R"
for f in $C/generated/shader_*.cpp; do clang++ $F -c $f -o $(basename $f .cpp).o & done; clang++ $F -I$C/generated -c snap.cpp -o snap.o & wait
clang++ snap.o shader_*.o -Wl,-z,norelro -Wl,-Ttext-segment=0x700000000000 -no-pie -o snap 2>&1 | tail -3 || true
[ -x snap ] || clang++ snap.o shader_*.o -o snap
