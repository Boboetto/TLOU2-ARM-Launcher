#!/bin/bash
# syn.sh <source file under src>…: compiles them for errors only (inside the container)
P=$HOME/Progetti/TLOU2-ARM/work; cd $P/shadPS4/build-arm64
base="$(grep -oE '^cd [^&]*&& .* -fsyntax-only ' $P/s/sizes.sh | sed 's/^cd [^&]*&& //')"
for f in "$@"; do ( eval "$base ../src/$f" 2>&1 | grep -E "error|Error" | head -12 | cut -c1-260; echo "$f done" ) & done; wait
