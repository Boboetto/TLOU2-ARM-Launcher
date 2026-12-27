#!/bin/bash
# hotlink2.sh gen|use: the whole game with the hot functions of that build in front (their copies in the parts stay unused)
M=$1; G=/work/rtest/out-checks/work; cd ~/tlou2-build/rtest/out-checks/work/pgo; X=
if [ $M = gen ]; then
 podman exec -w $G/pgo tlou2-build clang++ --target=aarch64-linux-gnu --sysroot=/work/sysroot-aarch64 -std=c++20 -O2 -fPIC -fvisibility=hidden -c prof.cpp -o prof.o || exit 1
 X="prof.o -Wl,-u,__llvm_profile_runtime libclang_rt.profile.a"
fi
[ $(ls $M/Hot*.o | wc -l) = $(ls Hot*.cpp | wc -l) ] || { echo "not all built"; exit 1; }
{ ls $M/Hot*.o; grep "^build /work/rtest/out-checks/librx_game.so" ../game/build.ninja | sed 's/^build [^:]*: ld //; s/ hot_init\.o/ hot_init_sleep.o/; s/|.*//' | tr ' ' '\n' | grep . | sed 's#^#../game/#'; } > $M.rsp
podman exec -w $G/pgo tlou2-build clang++ --target=aarch64-linux-gnu --sysroot=/work/sysroot-aarch64 -shared -fuse-ld=lld -Wl,-Bsymbolic,-z,now,--gc-sections,-z,muldefs,-soname,librx_game.so -o librx_game_$M.so @$M.rsp $X && ls -la librx_game_$M.so
podman exec -w $G/pgo tlou2-build llvm-nm -S --defined-only librx_game_$M.so | grep -c "F_16e4620"
