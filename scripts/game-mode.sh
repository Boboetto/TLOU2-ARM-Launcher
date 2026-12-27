#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
# game-mode.sh env            prints DISPLAY=... and APPID=... when Steam's Game Mode (gamescope) started the launcher, else nothing
# game-mode.sh pads           prints NAME=value lines: which gamepad the game has to use there
# game-mode.sh claim <appid>  tells gamescope that the window of the emulator belongs to that Steam entry
#
# The Flatpak launcher starts the game outside of its sandbox, so the game is no child of Steam: it does not inherit the
# screen of Game Mode, and gamescope, which looks for the entry among the parents of a window, would keep it hidden.
#
# The same goes for the gamepad: in Game Mode Steam reads the real one and gives the game a virtual one, which SDL passes over
# unless Steam's variables say otherwise. Without them no button reached the game (26 Dec 2026).
set -u
PROC="${PROC:-/proc}"
launches() { pgrep -f 'reaper SteamLaunch AppId=[0-9]+ -- .*(TLOU2ARM|tlou2-)'; }
case "${1:-}" in
  pads)
    vars=""
    for pid in $(launches); do
      vars="$(tr '\0' '\n' < "$PROC/$pid/environ" 2>/dev/null | grep -E '^(SDL_GAMECONTROLLER|SDL_GAMEPAD|SDL_JOYSTICK|SteamVirtualGamepad)[A-Za-z0-9_]*=')"
      [ -n "$vars" ] && break
    done
    [ -n "$vars" ] && echo "$vars"
    # Steam's own device: Valve, 11ff. When it is there, the real ones count no more.
    devices="${DEVICES:-$PROC/bus/input/devices}"
    if grep -qi '^I:.*Vendor=28de Product=11ff' "$devices"; then
      grep -q '^SDL_GAMECONTROLLER_ALLOW_STEAM_VIRTUAL_GAMEPAD=' <<< "$vars" || echo "SDL_GAMECONTROLLER_ALLOW_STEAM_VIRTUAL_GAMEPAD=1"
      if ! grep -q '^SDL_GAMECONTROLLER_IGNORE_DEVICES' <<< "$vars"; then
        others="$(awk '/^I:/{v=$3;p=$4;sub("Vendor=","",v);sub("Product=","",p)} /^H:.* js[0-9]/{if (tolower(v p) != "28de11ff") print "0x" v "/0x" p}' "$devices" | sort -u | paste -sd,)"
        [ -n "$others" ] && echo "SDL_GAMECONTROLLER_IGNORE_DEVICES=$others"
      fi
    fi
    # The window counts as being in the background as long as gamescope gives the focus to the launcher.
    echo "SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS=1" ;;
  env)
    for pid in $(launches); do
      vars="$(tr '\0' '\n' < "$PROC/$pid/environ" 2>/dev/null)" || continue
      grep -q '^GAMESCOPE_WAYLAND_DISPLAY=.' <<< "$vars" || continue # Steam on the desktop
      display="$(sed -n 's/^DISPLAY=//p' <<< "$vars" | tail -1)"
      appid="$(tr '\0' ' ' < "$PROC/$pid/cmdline" | grep -oE 'AppId=[0-9]+' | head -1)"
      [ -n "$display" ] && [ -n "$appid" ] && { echo "DISPLAY=$display"; echo "APPID=${appid#AppId=}"; exit 0; }
    done ;;
  claim)
    main="$(sed -n 's/^DISPLAY=//p' "$XDG_RUNTIME_DIR/gamescope-environment" 2>/dev/null)"
    for _ in $(seq 120); do
      sleep 1
      pid="$(pgrep -f '^[^ ]*/shadps4 -g ' | head -1)"; [ -n "$pid" ] || continue
      # triples: window, Steam entry, process
      list="$(xprop -display "${main:-:0}" -root GAMESCOPE_FOCUSABLE_WINDOWS 2>/dev/null | sed 's/.*= *//; s/,/ /g')"
      window="$(awk -v pid="$pid" '{for (i = 1; i + 2 <= NF; i += 3) if ($(i + 2) == pid) {print $i; exit}}' <<< "$list")"
      [ -n "$window" ] || continue
      xprop -id "$window" -f STEAM_GAME 32c -set STEAM_GAME "$2" && echo "game mode: window $window belongs to entry $2"
      exit
    done
    echo "game mode: the window of the game was not found" ;;
  *) echo "usage: $0 env | pads | claim <appid>"; exit 2 ;;
esac
