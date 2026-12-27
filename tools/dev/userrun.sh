#!/bin/bash
# userrun.sh <name> [VAR=VAL...]: the user plays from the intro on, everything is recorded: no time limit (LIMIT is not for this one), small film (25 pictures a second), full pictures, statistics. Saved games of its own in work/userhome, kept between runs; NEW=1 starts from scratch
S=${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}; cd ~/Progetti/TLOU2-ARM; n=$1; shift; H=$PWD/work/userhome
pgrep -f '^[^ ]*/shadps4 -g ' >/dev/null && { echo "a game is running"; exit 1; }
[ "$(df --output=avail -m . | tail -1)" -lt 6000 ] && { echo "less than 6 GB free"; exit 1; }
systemctl --user is-active -q tlou2-blackbox || { echo "the recorder is not running"; exit 1; }
[ -n "$NEW" ] && [ -d $H ] && { t=$(date +%Y%m%d-%H%M); mv $H work/saves/userhome-$t; mv $H.download work/saves/userhome.download-$t; }
[ -d $H ] || { cp -a work/testintro.tpl $H; mkdir -p $H.download; }
touch /var/tmp/$n.start; mkdir -p work/light
LIMIT=86400 TLOU2-ARM-Launcher/scripts/tlou2-play SHADPS4_HOME_DIR=$H SHADPS4_GAME_HEIGHT=${HEIGHT:-540} SHADPS4_AUTO_SCREENSHOT=20 SHADPS4_UPLOAD_STATS=1 SHADPS4_LIGHT_WATCH=25 SHADPS4_LIGHT_FILE=$PWD/work/light/$n.rgb "$@" > $S/$n.play 2>&1
grep -E "^DONE|^ERROR" $S/$n.play; L=$(ls -t logs/run-*.out.log | head -1); echo $L > $S/$n.log
find ~/.local/share/shadPS4/screenshots -name '*game*' -newer /var/tmp/$n.start | sort > $S/$n.pics; echo "$(wc -l < $S/$n.pics) pictures, $(( $(stat -c %s work/light/$n.rgb) / 43200 )) film frames"
python3 -I TLOU2-ARM-Launcher/scripts/session-report.py $L | tail -40
