#!/bin/bash
# oldspv.sh <folder> <hash>...: moves the translated programs (.spv) of these shaders out of the shader cache into the new folder work/<folder>, so that they are translated anew at first use. Refuses while a game runs.
C=~/.local/share/shadPS4/cache/CUSA10249-arm64; D=~/Progetti/TLOU2-ARM/work/$1; shift
pgrep -f '^[^ ]*/shadps4 -g ' >/dev/null && { echo "a game is running"; exit 1; }
[ -n "$(ls -A "$D" 2>/dev/null)" ] && { echo "$D is not empty"; exit 1; }
mkdir -p "$D"
for h in "$@"; do for f in "$C/$h"_*.spv; do [ -e "$f" ] && mv -n "$f" "$D/"; done; done
echo "$(ls "$D" | wc -l) files moved to $D"
