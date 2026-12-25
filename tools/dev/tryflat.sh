#!/bin/bash
# Starts the installed launcher, chooses Play by itself and says what became of the game. The saves are those of the tests.
timeout 460 flatpak run --env=TLOU2_LAUNCHER_SCRIPT="wait:4000,shot:$HOME/.var/app/io.github.Boboetto.TLOU2ARM/.local/state/tlou2-arm/a.png,ok,wait:3000,shot:$HOME/.var/app/io.github.Boboetto.TLOU2ARM/.local/state/tlou2-arm/b.png" io.github.Boboetto.TLOU2ARM > /var/tmp/tryflat.txt 2>&1; echo "launcher ended $? $(date +%T)"
