#!/bin/bash
# pairs.sh <match output> <preview sheets folder> <film.rgb> <out.jpg> [last ref picture 10000]: sheet of pairs, reference (left) and our film (right), with minute of the video and film frame
t=$(mktemp -d /var/tmp/pr.XXXX); i=0
while read c r f; do [ $r -gt ${5:-10000} ] && continue; i=$((i+1)); n=$(printf %03d $i); k=$((r%9))
 ( magick $2/s$(printf %03d $((r/9))).jpg -crop 320x180+$((k%3*320))+$((k/3*180)) +repage $t/a$n.png
   dd if=$3 bs=43200 skip=$f count=1 status=none | magick -size 160x90 -depth 8 rgb:- -resize 320x180 $t/b$n.png
   magick $t/a$n.png $t/b$n.png +append -gravity south -background black -fill white -splice 0x16 -pointsize 13 -annotate +0+0 "$((r/6)):$((r%6))0  film $f  $c" $t/p$n.png ) &
 [ $((i%4)) = 0 ] && wait; done < $1; wait
magick montage $t/p*.png -tile 3x -geometry +3+3 $4; rm -r $t
