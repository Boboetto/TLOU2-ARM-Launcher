#!/bin/bash
# Link librx_tlou2-hot.so: optimized Hot*.o + original objects with the hot symbols weakened.
set -e
cd /work/refs
until grep -q ALL-DONE obj/hot-build.txt 2>/dev/null; do sleep 30; done
grep -q 'rc=[1-9]' obj/hot-build.txt && { echo 'hot build failed'; exit 1; }
cat out/hot0.txt out/hot1.txt out/hot2.txt | awk '{print $1}' > obj/hot-names.txt
args=()
while read -r f; do args+=(--weaken-symbol=_ZN8rx_guest${#f}${f}EPN2rx12GuestContextE); done < obj/hot-names.txt
mkdir -p obj/weak
: > lib/objs-hot.txt
while read -r o; do
  b=obj/weak/$(basename $o)
  llvm-objcopy "${args[@]}" $o $b
  echo $b >> lib/objs-hot.txt
done < lib/objs-idle.txt
echo obj/Hot0.o obj/Hot1.o obj/Hot2.o >> lib/objs-hot.txt
clang++ --target=aarch64-linux-gnu --sysroot=/work/sysroot-aarch64 -fuse-ld=lld -shared -Wl,-soname,librx_tlou2.so -Wl,--gc-sections -Wl,-O1 -o lib/librx_tlou2-hot.so @lib/objs-hot.txt
echo LINKED
