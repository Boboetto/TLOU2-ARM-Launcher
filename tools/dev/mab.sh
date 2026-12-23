#!/bin/bash
# mab.sh <name>=[VAR=VAL,VAR=VAL] ...: the main menu once per variant (55 s), one picture of each side by side in pic/mab-<first name>.png
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; cd ~/Progetti/TLOU2-ARM; P=~/.local/share/shadPS4/screenshots; out=; first=${1%%=*}
for v in "$@"; do n=${v%%=*}; e=${v#*=}; while pgrep -f '^[^ ]*/shadps4 -g ' >/dev/null; do sleep 2; done; [ -n "$out" ] && sleep 30
  touch $S/$n.t0; DUR=${DUR:-55} bash $S/play.sh $n VK_DRIVER_FILES=$PWD/opt/turnip/icd.json TU_DEBUG=sysmem SHADPS4_NATIVE_MODULE=$PWD/opt/rx/librx_game.so SHADPS4_NATIVE_HOT= SHADPS4_AUTO_SCREENSHOT=5 $(sed -E 's/,([A-Z][A-Z0-9_]*=)/ \1/g' <<< "$e") > $S/$n.out 2>&1
  f=$(find $P -name 'CUSA*.png' -newer $S/$n.t0 -size +1500k | sort | tail -1); echo "$n [$e] ${f##*/}"; magick "$f" -resize 640x360 $S/pic/m-$n.png && out="$out $S/pic/m-$n.png"
  journalctl -k --since "2 min ago" --no-pager | grep -q "hangcheck recover" && { echo "GPU RESET"; break; }; done
magick $out +append $S/pic/mab-$first.png; echo "pic/mab-$first.png"
