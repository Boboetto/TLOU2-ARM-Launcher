#!/bin/bash
cd /work/refs/out
for g in 0 1 2; do
  ( s=$(date +%s); nice -n 10 clang++ -std=c++20 -O2 --target=aarch64-linux-gnu --sysroot=/work/sysroot-aarch64 -mcpu=cortex-a715+nosve+nobf16 -ffp-contract=off -fPIC -I../RecompileX/core/recompiler/include -I. -c Hot$g.cpp -o ../obj/Hot$g.o 2>../obj/Hot$g.err; echo "Hot$g rc=$? $(( $(date +%s) - s ))s" >> ../obj/hot-build.txt ) &
done
wait
echo ALL-DONE >> ../obj/hot-build.txt
