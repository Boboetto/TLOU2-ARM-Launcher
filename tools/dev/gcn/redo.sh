#!/bin/bash
# redo.sh: translates the shaders of list.inc again, builds the snap tool and checks all saved calls
cd "$(dirname "$0")"; C=../../shadPS4/src/video_core/cpu_shaders
for h in $(grep -o '[0-9a-f]\{16\}' $C/generated/list.inc); do python3 gdis.py 0x$h.gcn 2>/dev/null; python3 gcn2cpp.py 0x$h.s Shader_$h > $C/generated/shader_$h.cpp || exit 1; done
distrobox enter shadps4-dev -- bash "$PWD/snap.sh" </dev/null
for i in $(seq 0 ${N:-23}); do timeout 20 taskset -c 3-6 ./snap ../../snap/*_$i.snap; done > snap.out; grep -c "differs 0," snap.out; grep -v "differs 0," snap.out | cut -c1-170 | head -${ROWS:-40}
