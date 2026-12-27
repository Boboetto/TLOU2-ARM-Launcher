#!/bin/bash
# gameprof.sh street|room|ride: runs the measuring build of the game; counts only from the scene on, 60 s, then ends the game. Result: work/pgo/game/<scene>/game-<pid>.profraw
R=$HOME/Progetti/TLOU2-ARM; S=$R/work/s; w=$1; D=$R/work/pgo/game/$w; mkdir -p $D; cd $R; n=gp$w
E="SHADPS4_NATIVE_MODULE=$R/opt/rx/test/gen/librx_game.so SHADPS4_GAME_PROFILE=$D"
frames() { echo $(($(stat -c %s work/light/$n.rgb 2>/dev/null || echo 0)/43200)); }
rm -f work/light/$n.rgb $S/$n.stops $S/$n.log
case $w in
 street) P1=0 P2=0 SECS=420 bash $S/town.sh $n $E > $S/$n.out 2>&1 & until grep -q "^lup" $S/$n.stops 2>/dev/null; do sleep 2; kill -0 $! || exit 1; done; sleep 4;;
 room) SECS=420 bash $S/scene.sh $n testhome.tpl $E > $S/$n.out 2>&1 & until [ $(frames) -ge 4350 ]; do sleep 2; kill -0 $! || exit 1; done;;
 ride) SECS=420 bash $S/scene.sh $n testjackson.tpl $E > $S/$n.out 2>&1 & until [ $(frames) -ge ${FROM:-900} ]; do sleep 2; kill -0 $! || exit 1; done;;
esac
touch $D/again; echo "counting from frame $(frames) $(date +%T)"; sleep 62; ls -la $D; grep -a "\[profile\]" $(cat $S/$n.log) | tail -3; echo "until frame $(frames)"; bash $S/stop.sh; wait
