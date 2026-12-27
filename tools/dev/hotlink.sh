#!/bin/bash
# hotlink.sh <hot list: one F_ name a line, hottest first>: links the game library on the laptop with those functions first (parts from fsec.sh) -> /var/tmp/look/hot/librx_game.so
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; mkdir -p /var/tmp/look/hot
{ echo '#include <cstdint>'; echo 'namespace rx { struct GuestContext; }'; echo "namespace rx_guest { void $(head -1 $1)(rx::GuestContext*); void $(tail -1 $1)(rx::GuestContext*); }"
  echo "extern \"C\" __attribute__((visibility(\"default\"), used)) void (*const rx_hot_code[2])(rx::GuestContext*) = {rx_guest::$(head -1 $1), rx_guest::$(tail -1 $1)};"; } > /var/tmp/look/hot/hot_code.cpp
awk '{n=$1; printf "_ZN8rx_guest%d%sEPN2rx12GuestContextE\n", length(n), n}' $1 > /var/tmp/look/hot/order.txt
scp -q /var/tmp/look/hot/{hot_code.cpp,order.txt} laptop:tlou2-build/rtest/
cat > /var/tmp/look/hot/do.sh <<'E'
cd ~/tlou2-build/rtest/out-checks/work/game; ls *.o | sed 's/^/-/' >/dev/null
podman exec -w /work/rtest/out-checks/work/game tlou2-build bash -c '
clang++ --target=aarch64-linux-gnu --sysroot=/work/sysroot-aarch64 -std=c++20 -O2 -fPIC -fvisibility=hidden -c /work/rtest/hot_code.cpp -o ../hot_code.o || exit 1
n=0; for o in $(ls *.o); do if [ -e ../fsec/$o ]; then echo ../fsec/$o; else echo $o; fi; done > /tmp/objs; grep -c fsec /tmp/objs; echo ../hot_code.o >> /tmp/objs
taskset -c 0 nice -n 19 clang++ --target=aarch64-linux-gnu --sysroot=/work/sysroot-aarch64 -shared -fuse-ld=lld -Wl,-Bsymbolic,-z,now,--gc-sections,-soname,librx_game.so,--threads=1 -Wl,--symbol-ordering-file=/work/rtest/order.txt,--no-warn-symbol-ordering -Wl,-z,max-page-size=2097152 -o ../../librx_game_hot.so @/tmp/objs
llvm-readelf -lW ../../librx_game_hot.so | grep LOAD; llvm-nm ../../librx_game_hot.so | sort | grep -A0 -E "rx_hot_code|$(head -1 /work/rtest/order.txt)|$(tail -1 /work/rtest/order.txt)"; ls -la ../../librx_game_hot.so'
E
ssh laptop bash -s < /var/tmp/look/hot/do.sh && scp -q laptop:tlou2-build/rtest/out-checks/librx_game_hot.so /var/tmp/look/hot/librx_game.so && md5sum /var/tmp/look/hot/librx_game.so
