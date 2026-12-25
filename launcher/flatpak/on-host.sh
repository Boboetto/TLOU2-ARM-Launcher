#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-or-later
# Installed as tlou2-play and tlou2-prepare. The game needs its own graphics driver, a memory limit from systemd and the
# console's power profiles: it runs outside the sandbox, with the project's scripts. Their folder: ~/.config/tlou2-arm/scripts
# (one line), otherwise ~/TLOU2-ARM/TLOU2-ARM-Launcher/scripts. Signals are passed on; if the launcher dies, the script ends.
exec flatpak-spawn --host --watch-bus sh -c '
d=$(cat "$HOME/.config/tlou2-arm/scripts" 2>/dev/null); d=${d:-$HOME/TLOU2-ARM/TLOU2-ARM-Launcher/scripts}
[ -x "$d/$0" ] || { echo "ERROR Manca $d/$0"; exit 1; }
exec "$d/$0" "$@"' "$(basename "$0")" "$@"
