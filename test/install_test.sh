#!/bin/bash
# Simulated Batocera layout: install, launch from the Ports script, Alt+F4 during playback
# (what Hotkey+Start sends), Alt+F4 in the app, TERM during playback, uninstall.
set -u
OUT=/out/install; rm -rf $OUT; mkdir -p $OUT
mkdir -p /userdata/system /userdata/roms/ports
echo '<gameList><game><path>./Other.sh</path><name>Other</name></game></gameList>' > /userdata/roms/ports/gamelist.xml
echo "global.videooutput=screen" > /userdata/system/batocera.conf
echo "641x480.60.00" > /tmp/mode
cat > /usr/local/bin/batocera-resolution <<'S'
#!/bin/sh
[ "$1" = "--screen" ] && shift 2
case "$1" in currentMode) cat /tmp/mode;; setMode) echo "$2" > /tmp/mode; echo "setMode $2" >> /tmp/res.log;; esac
S
# The test container can be ARM. install.sh reads the CPU type from this stub.
cat > /usr/local/bin/uname <<'S'
#!/bin/sh
[ "$*" = "-m" ] && exec cat /tmp/arch
exec /usr/bin/uname "$@"
S
chmod +x /usr/local/bin/batocera-resolution /usr/local/bin/uname
Xvfb :99 -screen 0 641x480x24 -nolisten tcp >/dev/null 2>&1 & sleep 1
export DISPLAY=:99 SDL_AUDIODRIVER=dummy
python3 /app/test/mock_plex.py 32400 >/dev/null 2>&1 & sleep 1
V=$(sed -n 's/^VERSION = "\(.*\)"/\1/p' /app/batoplex/config.py)
B=batoplex-$V
TGZ=/app/dist/$B.tar.gz
PORTS=/userdata/roms/ports
cd /tmp && tar xzf "$TGZ"
echo aarch64 > /tmp/arch
if ! bash "$B/install.sh" > $OUT/arm.txt && grep -q "needs an x86_64 PC" $OUT/arm.txt &&
    [ ! -e /userdata/system/batoplex ] && [ ! -e "$PORTS/Batoplex.sh" ]; then
    echo "ARM install refused" >> "$OUT/result.txt"
fi
echo x86_64 > /tmp/arch
bash "$B/install.sh" | tee $OUT/install.txt
if grep -q 'BatoplexCRT-icon.png' "$PORTS/gamelist.xml" && grep -q 'BatoplexCRT-logo.png' "$PORTS/gamelist.xml" &&
    cmp "$PORTS/images/BatoplexCRT-icon.png" "$B/art/batoplex-cover.png" &&
    cmp "$PORTS/images/BatoplexCRT-logo.png" "$B/art/batoplex-logo.png"; then
    echo "ports artwork installed" >> "$OUT/result.txt"
fi
echo '{"mpv_extra":["--vo=x11","--hwdec=no","--ao=null"]}' > /userdata/system/batoplex/data/settings.json
echo '{"server_token":"mock-token-123456","server_url":"http://127.0.0.1:32400","server_name":"Mock"}' \
    > /userdata/system/batoplex/data/auth.json
ls -la /userdata/roms/ports /userdata/system/batoplex /userdata/system/batoplex/data > $OUT/tree.txt
[ -f /userdata/system/batoplex/fonts/OFL-NotoSansJP.txt ] && [ -f /userdata/system/batoplex/fonts/NotoSansJP-Rain.ttf ] \
    && echo "rain font and license: yes" >> $OUT/result.txt || echo "rain font and license: no" >> $OUT/result.txt

mpvcount() { pgrep -f 'input-ipc-server=/tmp/batoplex-mpv' | wc -l; }
# Run 1: open a movie, play, Alt+F4 to mpv (returns to app), Alt+F4 to app (exits).
/userdata/roms/ports/Batoplex.sh --script "waitidle,wait:120,ok,wait:60,ok,waitstart,wait:90,sh:echo playing > /tmp/r1" &
L=$!
for i in $(seq 1 60); do [ -f /tmp/r1 ] && break; sleep 0.5; done
echo "run1 mpv while playing: $(mpvcount)" >> $OUT/result.txt
xdotool search --name Batoplex 2>/dev/null | tail -1 > /dev/null
xdotool key alt+F4; sleep 3
echo "run1 mpv after alt+F4: $(mpvcount)" >> $OUT/result.txt
pgrep -f 'python3 -m batoplex' >/dev/null && echo "run1 app still open: yes" >> $OUT/result.txt
xdotool key alt+F4; sleep 3
pgrep -f 'python3 -m batoplex' >/dev/null && echo "run1 app after 2nd alt+F4: open" >> $OUT/result.txt || echo "run1 app after 2nd alt+F4: exited" >> $OUT/result.txt
wait $L; echo "run1 launcher exit: $?" >> $OUT/result.txt

# Run 2: TERM to the launcher during playback (what a Batocera kill does), after a mode change.
/userdata/roms/ports/Batoplex.sh --script "waitidle,wait:120,ok,wait:60,ok,waitstart,wait:90,sh:echo playing > /tmp/r2" &
L=$!
for i in $(seq 1 60); do [ -f /tmp/r2 ] && break; sleep 0.5; done
echo "320x240.60.00" > /tmp/mode
echo "run2 mpv while playing: $(mpvcount)" >> $OUT/result.txt
kill -TERM $L; sleep 4
echo "run2 mpv after TERM: $(mpvcount)" >> $OUT/result.txt
pgrep -f 'python3 -m batoplex' >/dev/null && echo "run2 app after TERM: open" >> $OUT/result.txt || echo "run2 app after TERM: exited" >> $OUT/result.txt
echo "run2 mode after: $(cat /tmp/mode)" >> $OUT/result.txt
cat /tmp/res.log >> $OUT/result.txt 2>/dev/null
cp /userdata/system/batoplex/data/launcher.log $OUT/ 2>/dev/null
stat -c '%a %n' /userdata/system/batoplex/data /userdata/system/batoplex/data/auth.json >> $OUT/result.txt

# Invalid arguments must stop removal before it changes the installation.
UNINSTALL=/userdata/system/batoplex/uninstall.sh
if ! bash "$UNINSTALL" --keep_data && ! bash "$UNINSTALL" --keep-data extra &&
    [ -f /userdata/system/batoplex/data/auth.json ] && [ -f /userdata/roms/ports/Batoplex.sh ]; then
    echo "invalid uninstall options refused" >> "$OUT/result.txt"
fi
if bash "$UNINSTALL" --keep-data && [ -f /userdata/system/batoplex/data/auth.json ] &&
    [ ! -e "$PORTS/images/BatoplexCRT-icon.png" ] && ! grep -q Batoplex "$PORTS/gamelist.xml" &&
    grep -q Other.sh "$PORTS/gamelist.xml" && bash "/tmp/$B/install.sh" &&
    [ -f /userdata/system/batoplex/data/auth.json ]; then
    echo "art removed and sign-in retained" >> "$OUT/result.txt"
fi
printf '%s\n' global.bootgame.path=/userdata/roms/ports/Batoplex.sh global.bootgame.cmd=batoplex \
    global.bootgame.path=/userdata/roms/ports/Other.sh global.bootgame.cmd=other >> /userdata/system/batocera.conf
bash /userdata/system/batoplex/uninstall.sh >> $OUT/result.txt
if grep -Fxq 'global.bootgame.path=/userdata/roms/ports/Other.sh' /userdata/system/batocera.conf &&
    grep -Fxq 'global.bootgame.cmd=other' /userdata/system/batocera.conf; then
    echo "other startup game preserved" >> "$OUT/result.txt"
fi
# Refuse to overwrite a foreign file.
echo "echo foreign" > /userdata/roms/ports/Batoplex.sh
bash "/tmp/$B/install.sh" >> $OUT/result.txt 2>&1; echo "install over foreign file exit: $?" >> $OUT/result.txt
rm /userdata/roms/ports/Batoplex.sh
echo "after uninstall:" >> $OUT/result.txt; ls -la /userdata/roms/ports /userdata/system >> $OUT/result.txt
