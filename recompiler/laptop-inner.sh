#!/bin/bash
# runs in the laptop's container: laptop-inner.sh <list|all> <bytes per file> <jobs> <tag>: translates and compiles for the RP6
cd /work/rx; N=out-$4; O=obj-$4; mkdir -p $O
[ -f b/build.ninja ] || cmake -S tool -B b -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_C_COMPILER=clang -DCMAKE_CXX_COMPILER=clang++ -DZYDIS_DIR=/work/rx/zydis | tail -1
ninja -C b -j$3 rx_hot 2>&1 | tail -1
./b/rx_hot eboot.elf $1 $N $2 || exit 1
f=$(grep -lE '^void F_(16e4620|f20)\(rx::GuestContext\* ctx\) \{' $N/Part*.cpp)
[ -n "$f" ] && { python3 -I idle_patch.py $f || exit 1; }
python3 -I fallback_patch.py $N/Part*.cpp | grep -E "fallback: ." ; cp tool/hot_init.cpp $N/
# waits for spin locks rest; constants become part of the code
ls $N/Part*.cpp | xargs -P $3 -n 70 python3 -I pause_patch.py eboot.elf || exit 1; cd $N
T="--target=aarch64-linux-gnu --sysroot=/work/sysroot-aarch64"
F="$T -std=c++20 -O2 -w -fdeclspec -mcpu=cortex-a715+nosve+nobf16 -ffp-contract=off -fno-math-errno -fno-strict-aliasing -fPIC -fvisibility=hidden -fno-exceptions -fno-stack-protector -DRX_DIRECT_TABLE -DRX_TRAP_UNALIGNED -DRX_FIXED_BASE=0x400000ull $HOT_FLAGS"
{
  echo "rule cc"; echo "  command = nice -n 10 clang++ $F -I../tool/include -I. -c \$in -o \$out"
  echo "rule ld"; echo "  command = clang++ $T -shared -fuse-ld=lld -Wl,-Bsymbolic,-z,now,--gc-sections,-soname,librx_hot.so -o \$out \$in"
  all=; for f in Part*.cpp HotTable.cpp hot_init.cpp; do o=../$O/${f%.cpp}.o; echo "build $o: cc $f"; all="$all $o"; done
  echo "build ../$O/librx_hot.so: ld$all"
} > build.ninja
s=$(date +%s); ninja -j$3 > ../$O/log 2>&1; grep -E "error|FAILED" ../$O/log | cut -c1-300 | head; echo "$(( $(date +%s) - s )) s"; ls -la ../$O/librx_hot.so
