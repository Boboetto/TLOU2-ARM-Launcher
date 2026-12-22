#!/bin/bash
# builds rx_hot and runs the comparison of the vector helpers
cd ~/Progetti/TLOU2-ARM/work/rx; pgrep -f '^[^ ]*/shadps4 -g ' >/dev/null && { echo "a game runs"; exit 1; }
distrobox enter shadps4-dev -- bash -c "cd $PWD; [ -f b/build.ninja ] || cmake -S tool -B b -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_C_COMPILER=clang -DCMAKE_CXX_COMPILER=clang++ -DZYDIS_DIR=\$PWD/../refs/icbto09_RecompileX/3rdparty/zydis | tail -1; nice ninja -C b -j3 rx_hot 2>&1 | grep -E 'error|warning: unused|Linking|no work' | head -30; clang++ -std=c++20 -O2 -w -fdeclspec -mcpu=cortex-a715+nosve -ffp-contract=off -Itool/include -Itest test/helpers.cpp -o b/helpers 2>&1 | grep -E 'error' | head -20; ./b/helpers" < /dev/null
