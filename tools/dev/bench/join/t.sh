# t.sh <items>...: joined shaders against the originals, results and cycles
cd "$(dirname "$0")"; export VK_DRIVER_FILES=$HOME/Progetti/TLOU2-ARM/opt/turnip/icd.json TU_DEBUG=sysmem; G=${G:-1024}
for p in "0x1d5cfaa806191968_0.cap 0x4b75a9fc247c78e0_0" "0x00000000f180b550_2.cap 0x00000000f180b550_0" "0x0d6285d1904090cc_4.cap 0x0d6285d1904090cc_0"; do set -- $p $@; c=$1 f=$2; shift 2
for n in $@; do ./join ../ir/sk/$f.spv $f.k.spv $n $G >/dev/null; CAP=$G JOIN=$n TIMES=${TIMES:-4096} HOW=1 RUNS=12 ../cap/cap ../../frames/ca1-cap/$c ../ir/sk/$f.spv $f.k.spv | grep -v less | tail -n +2; done; done
