#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
# Usage: launcher/flatpak/build.sh [version]   (after launcher/build.sh aarch64; needs only flatpak)
# Result: launcher/dist/TLOU2-ARM-<version>.flatpak. It holds the launcher alone: no game data, no recompiled game code.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
id=io.github.Boboetto.TLOU2ARM; version="${1:-0.1}"; bin=../dist/aarch64/tlou2-arm-launcher
[ -f "$bin" ] || { echo "first: launcher/build.sh aarch64" >&2; exit 1; }
work="$(mktemp -d)"; trap 'rm -rf "$work"' EXIT
# Nothing is compiled here, so the runtime stands in for the (large) SDK too.
flatpak build-init --arch=aarch64 "$work/app" "$id" org.kde.Platform org.kde.Platform 6.11
f="$work/app/files"
install -Dm755 "$bin" "$f/bin/tlou2-arm-launcher"
for s in tlou2-play tlou2-prepare tlou2-steam tlou2-art; do install -m755 on-host.sh "$f/bin/$s"; done
install -m755 powerprofilesctl "$f/bin/powerprofilesctl"
install -Dm644 "$id.desktop" "$f/share/applications/$id.desktop"
install -Dm644 "$id.svg" "$f/share/icons/hicolor/scalable/apps/$id.svg"
# Reads the folders where a copy of the game may be; writes only its own settings. org.freedesktop.Flatpak: see on-host.sh.
flatpak build-finish "$work/app" --command=tlou2-arm-launcher --socket=wayland --socket=fallback-x11 --share=ipc \
  --socket=pulseaudio --device=all --filesystem=home:ro --filesystem=/run/media:ro \
  --filesystem=~/.config/tlou2-arm:create --filesystem=~/.local/share/tlou2-arm:create --talk-name=org.freedesktop.Flatpak
flatpak build-export --arch=aarch64 "$work/repo" "$work/app" stable
mkdir -p ../dist
flatpak build-bundle --arch=aarch64 --runtime-repo=https://flathub.org/repo/flathub.flatpakrepo "$work/repo" "../dist/TLOU2-ARM-$version.flatpak" "$id" stable
ls -l "../dist/TLOU2-ARM-$version.flatpak"
