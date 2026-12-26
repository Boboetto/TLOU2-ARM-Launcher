#!/bin/bash
# thr.sh <seconds>: processor time per thread of the running game
p=$(pgrep -f '^[^ ]*/shadps4 -g ' | head -1); snap() { for t in /proc/$p/task/*; do echo "$(basename $t) $(cut -d')' -f2 $t/stat | awk '{print $12+$13}') $(tr ' ' _ < $t/comm)"; done; }
a=$(snap); sleep $1; snap | awk -v w=$1 'NR==FNR{b[$1]=$2;next}{d=$2-b[$1]; if(d>w)printf "%5.1f %% %s\n",d/w,$3}' <(echo "$a") - | sort -rn | head -${2:-16}
