#!/bin/bash
# trypad.sh <dir for pictures>: waits for the menu of a game started by tryflat.sh, plays with a virtual pad in the first scene, closes the game
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; T=${1:-/var/tmp}; cd $HOME/Progetti/TLOU2-ARM; touch /var/tmp/trypad.start; sleep 20
draws() { L=$(find logs -name 'run-*.out.log' -newer /var/tmp/trypad.start | tail -1); [ -n "$L" ] && tail -c 100000 $L | grep -a "\[stats\]" | tail -1 | grep -aoE "draws [0-9]+" | cut -d' ' -f2; }
for i in $(seq 60); do x=$(draws); [ "${x:-0}" -ge 150 ] && break; sleep 2; done
rm -f /var/tmp/trypad.go
python3 -I $S/vpad.py wait:4 a:0.3 wait:6 a:0.3 wait:6 a:0.3 wait:6 a:0.3 wait:6 a:0.3 until:/var/tmp/trypad.go wait:12 ly:-32000:6 wait:3 ly:-32000:6 wait:6 start:0.3 wait:6 back+start:2.6 wait:1 > /var/tmp/trypad.txt 2>&1 & v=$!
for i in $(seq 100); do sleep 2; x=$(draws); [ "${x:-0}" -gt 900 ] && break; kill -0 $v 2>/dev/null || break; done; touch /var/tmp/trypad.go
for n in 1 2 3 4 5 6; do sleep 5; spectacle -b -n -f -o $T/d$n.png 2>/dev/null; done; wait; echo "trial over $(date +%T), waited $i"
