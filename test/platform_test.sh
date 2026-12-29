#!/bin/sh
# Exercise actual SDL windows and a virtual pad without access to physical devices.
set -eu
export DISPLAY=:98 SDL_AUDIODRIVER=dummy LIBGL_ALWAYS_SOFTWARE=1
for size in 640x480 720x576; do
    Xvfb "$DISPLAY" -screen 0 "${size}x24" -nolisten tcp &
    pid=$!
    sleep 1
    python3 - "$size" <<'PY'
import ctypes
import sys
from types import SimpleNamespace

import pygame
from batoplex import inputs, plex
from batoplex.app import App

pygame.display.init()
size = tuple(map(int, sys.argv[1].split("x")))
assert pygame.display.get_desktop_sizes()[0] == size
app = App.__new__(App)
app.pg = pygame
app.args = SimpleNamespace(window=False, fullscreen=False)
app._open_display()
pygame.display.flip()
assert pygame.display.get_window_size() == size
assert plex.PAL == (size[1] == 576)
pad = inputs.Input()
sdl = ctypes.CDLL("libSDL2-2.0.so.0")
sdl.SDL_JoystickOpen.restype = ctypes.c_void_p
for _ in range(2):
    index = sdl.SDL_JoystickAttachVirtual(1, 6, 15, 1)
    assert index >= 0
    handle = ctypes.c_void_p(sdl.SDL_JoystickOpen(index))
    assert handle.value
    def events():
        for event in pygame.event.get():
            pad.handle(event)
    events()
    assert pad.controllers
    assert sdl.SDL_JoystickSetVirtualButton(handle, pygame.CONTROLLER_BUTTON_DPAD_RIGHT, 1) == 0
    events()
    assert inputs.RIGHT in pad.down
    sdl.SDL_JoystickClose(handle)
    assert sdl.SDL_JoystickDetachVirtual(index) == 0
    events()
    assert not pad.controllers and not pad.down
pygame.quit()
print("Display and controller passed", size)
PY
    kill "$pid"
    wait "$pid" || true
done
