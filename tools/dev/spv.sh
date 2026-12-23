#!/bin/bash
# spv.sh <list file: path name>...: disassembles cached shaders into dis/<name>.txt and checks them (run inside the container)
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}
while read f h; do spirv-dis --no-color $f -o $S/dis/$h.txt; echo "$h $(wc -l < $S/dis/$h.txt) lines"; spirv-val --target-env vulkan1.3 $f 2>&1 | head -2; done < ${1:-$S/gw.lst}
