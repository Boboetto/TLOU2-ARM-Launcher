#!/bin/bash
# refthumbs.sh <folder of preview sheets sNNN.jpg, 3x3 of 320x180> <out.rgb>: one 160x90 RGB picture per 10 s of the reference video, for match.c
t=$(mktemp -d /var/tmp/rt.XXXX); ls $1/s*.jpg | nice -n 15 taskset -c 0-2 xargs -P3 -I{} sh -c 'magick {} -crop 320x180 +repage -resize 160x90! -depth 8 rgb:'$t'/$(basename {} .jpg).rgb'
cat $t/s*.rgb > $2; rm -r $t; echo "$(( $(stat -c %s $2)/43200 )) pictures"
