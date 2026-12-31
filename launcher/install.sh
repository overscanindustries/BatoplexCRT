#!/bin/bash
# Install Batoplex on Batocera. Run as root on the Batocera PC from the unpacked bundle:
#   cd /userdata/system/batoplex-1.1.0 && bash install.sh
# Writes only:
#   /userdata/system/batoplex/            app, fonts, art/ (screen savers), optional native/ (visualizer),
#                                         uninstall.sh,
#                                         data/ (settings, token, cache, visualizer/ presets)
#   /userdata/roms/ports/Batoplex.sh      menu launcher
#   /userdata/roms/ports/Batoplex.sh.keys Hotkey+Start exit
#   /userdata/roms/ports/images/ and the Batoplex entry in gamelist.xml
# Settings > Start on Boot (off by default) sets global.bootgame.* in batocera.conf.
# Nothing in /boot, /usr, /etc, or the overlay changes. Remove with
#   bash /userdata/system/batoplex/uninstall.sh
set -eu
SRC="$(cd "$(dirname "$0")" && pwd)"
APP=/userdata/system/batoplex

[ -d /userdata/system ] || { echo "This is not a Batocera system (/userdata/system is missing)."; exit 1; }
ARCH="$(uname -m)"
[ "$ARCH" = x86_64 ] || {
    echo "BatoplexCRT needs an x86_64 PC. This computer is $ARCH. Raspberry Pi and other ARM boards are not supported."
    echo "See https://github.com/overscanindustries/BatoplexCRT#hardware"
    exit 1
}
echo "Checking the system (read-only)..."
python3 -c 'import sys; assert sys.version_info >= (3, 9)' || { echo "Python 3.9+ is required."; exit 1; }
python3 -c 'import pygame' 2>/dev/null || { echo "pygame is missing. Batocera 43 ships it; stop."; exit 1; }
command -v mpv >/dev/null || echo "WARNING: mpv was not found. Browsing works, playback does not."

echo "Installing to $APP ..."
python3 -B "$SRC/installer.py" install
command -v parec >/dev/null || echo "NOTE: parec was not found. The visualizer will not follow the music."

echo "Refreshing the game list..."
curl -s -m 5 http://localhost:1234/reloadgames >/dev/null 2>&1 || echo "Reload the game lists from the menu (or restart EmulationStation)."
echo "Done. Open Ports > BatoplexCRT."
