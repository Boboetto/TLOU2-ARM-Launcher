#!/bin/bash
# dis.sh <start> <end> [filter regex]: disassembles the game's code (addresses without the module base)
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/scratch}; python3 -I - $1 $2 <<'E'
import sys
a,b=[int(x,16) for x in sys.argv[1:3]]; f=open("/home/armada/Progetti/TLOU2-ARM/work/rx/eboot.elf","rb"); f.seek(a+0x4000); open("${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/scratch}/dis.bin","wb").write(f.read(b-a))
E
distrobox enter shadps4-dev -- objdump -D -b binary -m i386:x86-64 -M intel --adjust-vma=0x$1 $S/dis.bin </dev/null | cut -f1,3 | grep -vP "\t$" | sed -n '8,$p' | grep -E "${3:-.}" | cut -c1-110
