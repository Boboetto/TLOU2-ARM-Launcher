#!/bin/bash
# now.sh [n]: the last lines of the running (or last) run: speed, CPU and GPU per frame, kept shadow maps
cd /var/home/armada/Progetti/TLOU2-ARM; L=$(ls -t logs/run-*.out.log | head -1); sed 's/\x1b\[[0-9;]*m//g' $L > /var/tmp/now.txt; grep -a "\[shadows\]" /var/tmp/now.txt | sed 's/.*\[shadows\]//' | tail -3
grep -a "\[stats\]" /var/tmp/now.txt | sed -E 's/.*\[stats\] ([0-9.]+) fps.*cpu ([0-9]+) idle ([0-9]+) \| (draws [0-9]+ dispatches [0-9]+).*in the kernel ([0-9.]+).*gpu ([0-9.]+) Mcycles, ([0-9.]+) ms.*/\1 cpu \2 idle \3 \4 k \5 gpu \6 \7/' | tail -${1:-10}; grep -aE "Critical|Device lost|Assertion" /var/tmp/now.txt | cut -c1-200 | tail -3; date +%T
