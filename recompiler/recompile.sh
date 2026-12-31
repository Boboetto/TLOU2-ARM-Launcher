#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
# recompile.sh <folder of your game> <output folder> [work folder]
# Your copy's eboot.bin and libraries -> ARM64: librx_game.so and libs/librx_<library>.so. The result is your game's code in
# another form: it stays on your devices. Works on the console itself or on a PC (then SYSROOT=<Fedora ARM64 root>).
# Needs clang (22), lld, cmake, ninja, python3 and Zydis (ZYDIS_DIR=<its source>, otherwise fetched). JOBS=<n>.
# Prints PROGRESS <n> <total> <text>, DONE or ERROR <text>. Stopped half way it goes on from there the next time.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
fail() { echo "ERROR $1"; exit 1; }
[ $# -ge 2 ] || { sed -n 3,8p "$0"; exit 1; }
game="$(realpath "$1")"; mkdir -p "$2/libs"; out="$(realpath "$2")"; mkdir -p "${3:-$2/work}"; work="$(realpath "${3:-$2/work}")"
jobs="${JOBS:-$(nproc)}"; zydis_version=v4.1.1
[ -f "$game/eboot.bin" ] || fail "Non trovo eboot.bin in $game"
for t in clang++ ld.lld cmake ninja python3; do command -v "$t" >/dev/null || fail "Manca il programma $t"; done

echo "PROGRESS 0 100 Preparo il ricompilatore"
zydis="${ZYDIS_DIR:-$work/zydis}"
[ -f "$zydis/CMakeLists.txt" ] || git clone -q --depth 1 --recurse-submodules --shallow-submodules -b $zydis_version https://github.com/zyantific/zydis "$zydis" >&2 || fail "Non riesco a scaricare Zydis"
[ -f "$work/tool/build.ninja" ] || cmake -S "$here/tool" -B "$work/tool" -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_C_COMPILER=clang -DCMAKE_CXX_COMPILER=clang++ -DZYDIS_DIR="$zydis" >&2
ninja -C "$work/tool" -j"$jobs" rx_hot >&2

# What the result depends on: the code of the game and these tools. Anything else changed: start again.
stamp="$( (cat "$game/eboot.bin" "$game"/sce_module/*.prx "$here"/*.py "$here/recompile.sh"; find "$here/tool" -type f -print0 | sort -z | xargs -0 cat) | sha256sum | cut -c1-32)"
[ "$(cat "$work/stamp" 2>/dev/null)" = "$stamp" ] || { rm -rf "$work/game" "$work"/lib-*; echo "$stamp" > "$work/stamp"; }

common="-std=c++20 -O2 -w -fdeclspec -mcpu=cortex-a715+nosve+nobf16 -ffp-contract=off -fno-math-errno -fno-strict-aliasing -fPIC
 -fvisibility=hidden -fno-exceptions -fno-stack-protector -DRX_DIRECT_TABLE"
target=""; [ -z "${SYSROOT:-}" ] || target="--target=aarch64-linux-gnu --sysroot=$SYSROOT"

rules() { # rules <folder> <library> <flags>: build.ninja for all parts of a folder
  local f all=""
  {
    echo "rule cc"; echo "  command = nice -n 10 clang++ $target $(echo $common) $3 -I$here/tool/include -I. -c \$in -o \$out"
    echo "rule ld"; echo "  command = clang++ $target -shared -fuse-ld=lld -Wl,-Bsymbolic,-z,now,--gc-sections,-soname,$(basename "$2") -o \$out @\$out.rsp"
    echo "  rspfile = \$out.rsp"; echo "  rspfile_content = \$in"
    for f in "$1"/Part*.cpp "$1"/HotTable.cpp "$1"/hot_init.cpp; do f="$(basename "$f" .cpp)"; echo "build $f.o: cc $f.cpp"; all="$all $f.o"; done
    echo "build $2: ld$all"
  } > "$1/build.ninja"
}
compile() { # compile <folder> <first percent> <last percent> <text>
  local line
  { NINJA_STATUS="[%f/%t] " ninja -C "$1" -j"$jobs" 2>&1; echo "end $?"; } | while IFS= read -r line; do
    case "$line" in
      "end 0") ;;
      "end "*) exit 1 ;;
      \[*/*\]*) line="${line%%]*}"; line="${line#[}"; echo "PROGRESS $(( $2 + ($3 - $2) * ${line%/*} / ${line#*/} )) 100 $4" ;;
      *) echo "$line" >&2 ;;
    esac
  done || fail "La compilazione non è riuscita"
}

for module in libc libSceFios2; do
  d="$work/lib-$module"; from="$game/sce_module/$module.prx"
  [ -f "$from" ] || fail "Non trovo $module.prx"
  if [ ! -f "$d/ready" ]; then
    echo "PROGRESS 1 100 Traduco le librerie del gioco"
    rm -rf "$d"; mkdir -p "$d"
    python3 -I "$here/unself.py" "$from" "$d/module.elf" >&2 || fail "$module.prx non si può leggere"
    "$work/tool/rx_hot" "$d/module.elf" all "$d" 400000 >&2
    jit=-; [ $module != libc ] || jit=24940,242f0,20b90,20cd0,20750,b3640,b35f0,aae20,aade0
    python3 -I "$here/lib_patch.py" $jit "$d"/Part*.cpp >&2
    cp "$here/tool/hot_init.cpp" "$d/"; rules "$d" "$out/libs/librx_$module.so" ""; touch "$d/ready"
  fi
  compile "$d" 1 3 "Compilo le librerie del gioco"
done

d="$work/game"
if [ ! -f "$d/ready" ]; then
  echo "PROGRESS 3 100 Traduco il codice del gioco"
  rm -rf "$d"; mkdir -p "$d"
  python3 -I "$here/unself.py" "$game/eboot.bin" "$work/eboot.elf" >&2 || fail "eboot.bin non si può leggere"
  "$work/tool/rx_hot" "$work/eboot.elf" all "$d" 2700000 >&2
  other="Questa versione del gioco non è quella conosciuta"
  part() { grep -lE "^void F_($1)\(rx::GuestContext\* ctx\) \{" "$d"/Part*.cpp; }
  f="$(part '16e4620|f20')" || fail "$other"
  python3 -I "$here/idle_patch.py" $f >&2
  python3 -I "$here/fallback_patch.py" "$d"/Part*.cpp | grep -E "fallback: ." >&2 || true
  for p in dt_patch:16eea30 icon_patch:19615c0 lod_patch:1a82120 sync_log:1b58a80; do
    f="$(part "${p#*:}")" || fail "$other"; python3 -I "$here/${p%:*}.py" "$f" "$f.new" >&2; mv "$f.new" "$f"
  done
  ls "$d"/Part*.cpp | xargs -P "$jobs" -n 70 python3 -I "$here/pause_patch.py" "$work/eboot.elf" >&2
  ls "$d"/Part*.cpp | xargs -P "$jobs" -n 70 python3 -I "$here/check_patch.py" >&2
  f="$(part 211d9e0)" || fail "$other"; python3 -I "$here/cloth_patch.py" "$f" >&2
  cp "$here/tool/hot_init.cpp" "$d/"
  rules "$d" "$out/librx_game.so" "-DRX_TRAP_UNALIGNED -DRX_FIXED_BASE=0x400000ull"; touch "$d/ready"
fi
compile "$d" 5 100 "Compilo il codice del gioco"
echo DONE
