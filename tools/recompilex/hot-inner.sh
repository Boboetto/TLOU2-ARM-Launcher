#!/bin/bash
# runs in the container: hot-inner.sh <list|all> <bytes per file> <jobs> <tag>
cd ~/Progetti/TLOU2-ARM/work/rx; N=out-$4; O=obj-$4; mkdir -p $O
./b/rx_hot eboot.elf $1 $N $2 || exit 1
f=$(grep -lE '^void F_(16e4620|f20)\(rx::GuestContext\* ctx\) \{' $N/Part*.cpp)
[ -n "$f" ] && { python3 -I ../../TLOU2-ARM-Launcher/tools/recompilex/idle_patch.py $f || exit 1; }
cp tool/hot_init.cpp $N/; cd $N
F="-std=c++20 -O2 -w -fdeclspec -mcpu=cortex-a715+nosve+nobf16 -ffp-contract=off -fno-math-errno -fno-strict-aliasing -fPIC -fvisibility=hidden -fno-exceptions -fno-stack-protector -DRX_DIRECT_TABLE $HOT_FLAGS"
{
  echo "rule cc"; echo "  command = nice -n 10 clang++ $F -I../tool/include -I. -c \$in -o \$out"
  echo "rule ld"; echo "  command = clang++ -shared -fuse-ld=lld -Wl,-Bsymbolic,-z,now,--gc-sections,-soname,librx_hot.so -o \$out \$in"
  all=; for f in Part*.cpp HotTable.cpp hot_init.cpp; do o=../$O/${f%.cpp}.o; echo "build $o: cc $f"; all="$all $o"; done
  echo "build ../$O/librx_hot.so: ld$all"
} > build.ninja
s=$(date +%s); ninja -j$3 > ../$O/log 2>&1; grep -E "error|FAILED" ../$O/log | cut -c1-300 | head; echo "$(( $(date +%s) - s )) s"; ls -la ../$O/librx_hot.so
