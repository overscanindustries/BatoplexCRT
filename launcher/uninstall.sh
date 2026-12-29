#!/bin/bash
# Remove Batoplex from Batocera. Default: remove everything, including the Plex sign-in token.
#   bash /userdata/system/batoplex/uninstall.sh            # remove all
#   bash /userdata/system/batoplex/uninstall.sh --keep-data # keep settings and sign-in
# After a full removal, also remove the "Batoplex" device at https://plex.tv/devices
set -eu
APP=/userdata/system/batoplex
PORTS=/userdata/roms/ports
if [ "$#" -eq 0 ]; then
    KEEP=0
elif [ "$#" -eq 1 ] && [ "$1" = "--keep-data" ]; then
    KEEP=1
else
    echo "Usage: bash uninstall.sh [--keep-data]" >&2
    exit 2
fi

[ ! -L "$APP" ] && [ ! -L "$APP/installer.py" ] || { echo "Refusing linked installation."; exit 1; }
python3 -B "$APP/installer.py" check

pkill -f 'input-ipc-server=/tmp/batoplex-mpv' 2>/dev/null || true
pkill -f 'input-ipc-server=/tmp/batoplex-audio' 2>/dev/null || true
pkill -f 'python3 -m batoplex' 2>/dev/null || true
pkill -f 'bpx-milkdrop.*--window' 2>/dev/null || true
pkill -f 'title=Batoplex Visualizer' 2>/dev/null || true
pkill -f 'client-name=batoplex-vis' 2>/dev/null || true
# Start on Boot (Settings) writes the boot game keys of ES; remove them only if they are ours.
CONF=/userdata/system/batocera.conf
# The last path takes effect when the file contains duplicate settings.
if [ -f "$CONF" ] && [ "$(sed -n 's/^global\.bootgame\.path=//p' "$CONF" | tail -n 1)" = "$PORTS/Batoplex.sh" ]; then
    sed -i -e '/^global\.bootgame\.path=/d' -e '/^global\.bootgame\.cmd=/d' "$CONF"
    echo "removed Start on Boot from $CONF"
fi
python3 -B "$APP/installer.py" remove "$KEEP"
curl -s -m 5 http://localhost:1234/reloadgames >/dev/null 2>&1 || true
echo "Batoplex is removed."
