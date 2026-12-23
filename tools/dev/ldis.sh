#!/bin/bash
# ldis.sh <start> <end> [elf]: disassembles code of the C library (addresses in the module)
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; python3 -I -c "
a,b=int('$1',16),int('$2',16);d=open('${3:-$S/../rx/mods/libc.elf}','rb').read();open('$S/ldis.bin','wb').write(d[a+0x4000:b+0x4000])"
distrobox enter shadps4-dev -- objdump -D -b binary -m i386:x86-64 -M intel --adjust-vma=0x$1 $S/ldis.bin </dev/null | cut -f1,3 | sed -n '8,$p' | grep -vP ":\t?$" | cut -c1-110
