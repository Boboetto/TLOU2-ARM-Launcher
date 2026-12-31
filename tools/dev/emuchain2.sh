#!/bin/bash
# emuchain2.sh: a fresh profile of the emulator from today's heavy scenes: counting build, three scenes (at.sh), merged, optimised build. The build before it stays in work/keep/shadps4-before-pgo
R=$HOME/Progetti/TLOU2-ARM; S=$R/work/s; D=$R/work/pgo/emu2; mkdir -p $D; cd $R; ok() { [ ! -e $XDG_RUNTIME_DIR/tlou2-user-plays ]; }
back() { cp work/keep/shadps4-before-pgo opt/shadps4-arm64/shadps4.new && mv opt/shadps4-arm64/shadps4.new opt/shadps4-arm64/shadps4; echo "the build without counting is back"; }
until ! pgrep -f '^[^ ]*/shadps4 -g ' >/dev/null; do sleep 3; done
ok || exit 1; bash $S/emupgo.sh gen; grep -q "build installed" $S/cool.out || { back; exit 1; }; date +%T
one() { # name stage what
  ok || { back; exit 1; }; rm -f $D/$1.profraw
  REST=45 WARM=8 SHOT=0 NOCOST=SHADPS4_EMPTY=1 bash $S/at.sh em$1 $2 "$3; cp $D/$1.profraw $D/$1.keep" SHADPS4_BETWEEN=1 LLVM_PROFILE_FILE=$D/$1.profraw SHADPS4_FRAME_STATS=1
  [ -s $D/$1.profraw ] || cp $D/$1.keep $D/$1.profraw; rm -f $D/$1.keep; ls -la $D/$1.profraw; }
one forest sea-horse-approach-forest-start 'python3 -I $S/still_move.py emforest 10 $S/forest.steps'
one seattle sea-hub-explore 'python3 -I $S/still_move.py emseattle 25 $S/film-walk.steps'
one room pat-ellie-at-home 'sleep 60'
back; [ -s $D/forest.profraw ] && [ -s $D/seattle.profraw ] || { echo "a profile is missing"; exit 1; }
distrobox enter shadps4-dev -- bash -c "cd $D && llvm-profdata merge -o ../emu2.profdata -weighted-input=2,forest.profraw -weighted-input=2,seattle.profraw -weighted-input=1,room.profraw" </dev/null || exit 1; ls -la work/pgo/emu2.profdata; date +%T
sleep 30; ok && bash $S/emupgo.sh use emu2; tail -2 $S/cool.out; date +%T
