#!/bin/bash
# icrun.sh: starts the menu and prints the game's picture records from its memory (iconrec.py), 45 s after the start
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; cd ~/Progetti/TLOU2-ARM
while pgrep -f '^[^ ]*/shadps4 -g ' >/dev/null; do sleep 2; done; sleep 25
(DUR=80 bash $S/mab.sh ${1:-icrec}=SHADPS4_AUTO_PRESS=cross:36,cross:44${2:+,$2} > $S/icrun.mab 2>&1 &)
for i in $(seq 60); do sleep 1; P=$(pgrep -f '^[^ ]*/shadps4 -g ' | head -1); [ -n "$P" ] && break; done; sleep 48
timeout 60 python3 -I $S/iconrec.py $P > $S/iconrec.txt 2>&1; cut -c1-200 $S/iconrec.txt | head -60
