#!/bin/bash
# icons.sh <name> <library>: menu with the icon test library; screenshots every 5 s, then the lines about pictures
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; cd ~/Progetti/TLOU2-ARM
while pgrep -f '^[^ ]*/shadps4 -g ' >/dev/null; do sleep 2; done
touch /var/tmp/icons.start
DUR=${DUR:-75} bash $S/mab.sh $1=SHADPS4_NATIVE_MODULE=$PWD/opt/rx/test/$2,SHADPS4_AUTO_SCREENSHOT=5,SHADPS4_AUTO_PRESS=${KEYS:-cross:42,cross:50},VK_DRIVER_FILES=$PWD/opt/turnip/icd.json,TU_DEBUG=sysmem 2>&1 | tail -3
L=$(ls -t logs/run-*.out.log | head -1); grep -a "\[icon\]" $L | cut -c1-200 | head -30; find ~/.local/share/shadPS4/screenshots -name '*game*' -newer /var/tmp/icons.start | sort | tail -14
