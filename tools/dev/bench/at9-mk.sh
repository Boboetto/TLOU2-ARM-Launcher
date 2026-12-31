#!/bin/bash
# mk.sh: builds the bench of the sound decoder: as it is in LibAtrac9 (0), with the vector transform of before (1), new (2). In the container, no game may run
cd "$(dirname "$0")"; F="-O2 -mcpu=native -w"; A=../../shadPS4/src/core/libraries/ajm/at9_imdct.c
clang $F -Iold old/*.c bench.c -o b0 -lm || exit 1
[ -e $A ] && cp $A at9_imdct.c; mkdir -p o; for f in old/*.c; do [ $f = old/imdct.c ] || clang $F -Iold -c $f -o o/$(basename $f .c).o; done; clang $F -Iold o/*.o at9_imdct.c bench.c -o b1 -lm || exit 1
clang -O3 -ffp-contract=fast -mcpu=native -Inew new/*.c bench.c -o b2 -lm || exit 1; ls -la b0 b1 b2
