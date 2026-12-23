#!/bin/bash
# after.sh: after a restart: three menu starts on film (fog), then the icon probe in the menu, then the ride with the live numbers
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; cd ~/Progetti/TLOU2-ARM
NOBUILD=1 bash $S/fogtest.sh 3
sleep 25; rm -f /var/tmp/icons.txt; DUR=75 bash $S/mab.sh icon2=SHADPS4_NATIVE_MODULE=$PWD/opt/rx/test/librx_icon2.so,SHADPS4_AUTO_PRESS=cross:36,cross:44
L=$(ls -t logs/run-*.out.log | head -1); sed 's/\x1b\[[0-9;]*m//g' $L | grep -a "\[icon\]" | grep -a "html/" | cut -c1-200 | sort | uniq -c | head -30; ls -la /var/tmp/icons.txt
