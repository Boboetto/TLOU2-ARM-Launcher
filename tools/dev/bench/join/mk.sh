# mk.sh [items] [groups]: joins the shaders in ../ir/sk/l.txt and checks them
cd "$(dirname "$0")"; c++ -std=c++23 -O1 -Wall -I ../../shadPS4/src join.cpp -o join || exit
for f in $(cat ../ir/sk/l.txt); do ./join ../ir/sk/$f.spv $f.j.spv ${1:-16} ${2:-1024} && spirv-val --target-env vulkan1.3 --scalar-block-layout $f.j.spv; done
