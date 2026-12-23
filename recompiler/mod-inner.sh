#!/bin/bash
# in the laptop container: mod-inner.sh <module> <jobs>: translates and compiles a library of the game (mods/<module>.elf)
cd /work/rx; m=$1; N=out-$m; O=obj-$m; rm -rf $N; mkdir -p $N $O
./b/rx_hot mods/$m.elf all $N 400000 > $O/report || exit 1
j=-; [ $m = libc ] && j=24940,242f0,20b90,20cd0,20750,b3640,b35f0,aae20,aade0; python3 -I lib_patch.py $j $N/Part*.cpp; cp tool/hot_init.cpp $N/; cd $N
T="--target=aarch64-linux-gnu --sysroot=/work/sysroot-aarch64"
F="$T -std=c++20 -O2 -w -fdeclspec -mcpu=cortex-a715+nosve+nobf16 -ffp-contract=off -fno-math-errno -fno-strict-aliasing -fPIC -fvisibility=hidden -fno-exceptions -fno-stack-protector -DRX_DIRECT_TABLE"
{
  echo "rule cc"; echo "  command = nice -n 10 clang++ $F -I../tool/include -I. -c \$in -o \$out"
  echo "rule ld"; echo "  command = clang++ $T -shared -fuse-ld=lld -Wl,-Bsymbolic,-z,now,--gc-sections,-soname,librx_$m.so -o \$out \$in"
  all=; for f in Part*.cpp HotTable.cpp hot_init.cpp; do o=../$O/${f%.cpp}.o; echo "build $o: cc $f"; all="$all $o"; done
  echo "build ../$O/librx_$m.so: ld$all"
} > build.ninja
s=$(date +%s); ninja -j$2 > ../$O/log 2>&1; grep -E "error|FAILED" ../$O/log | cut -c1-300 | head; echo "$(( $(date +%s) - s )) s"; ls -la ../$O/librx_$m.so
