#!/bin/bash
# Check the optional engine with a test pattern and software rendering.
set -eu
export DISPLAY=:96 LIBGL_ALWAYS_SOFTWARE=1
Xvfb "$DISPLAY" -screen 0 640x480x24 -nolisten tcp &
sleep 1
cd /tmp
tar xzf "$1"
cd batoplex-*/native
mkdir -p presets
printf '%s\n' '[preset00]' 'fDecay=0.95' 'wave_r=0.5' 'wave_g=0.7' 'wave_b=0.8' > presets/test.milk
for preset in presets/*.milk; do
    echo "$preset"
    timeout -k 2 20 ./bpx-milkdrop --window --ctl-fd 3 "$preset" \
        3< <(sleep 5; echo quit) </dev/null > /tmp/renderer.log 2>&1 || { cat /tmp/renderer.log; exit 1; }
    cat /tmp/renderer.log
    grep -q '^ready ' /tmp/renderer.log
    if grep -q 'preset failed' /tmp/renderer.log; then exit 1; fi
done
