#!/bin/sh
# Create an installer from the reviewed file list.
set -eu
cd "$(dirname "$0")/.."
if [ "${BATOPLEX_NO_NATIVE:-0}" != 1 ]; then
    sh native/build.sh
fi
python3 tools/bundle.py
