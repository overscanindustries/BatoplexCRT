import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(__file__))
os.environ.setdefault("BATOPLEX_HOME", tempfile.mkdtemp())
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402

from batoplex import mpv, sounds  # noqa: E402


class TestSounds(unittest.TestCase):
    def test_gating(self):
        on, off = {"menu_sounds": True}, {"menu_sounds": False}
        self.assertTrue(sounds.wanted(on, "hearth", busy=False))
        self.assertFalse(sounds.wanted(off, "hearth", busy=False))   # default Off
        self.assertFalse(sounds.wanted(on, None, busy=False))        # theme without sounds
        self.assertFalse(sounds.wanted(on, "hearth", busy=True))     # video, music, theme music

    def test_mixer_closes_before_mpv_starts(self):
        pygame.init()
        self.assertTrue(sounds.play("hearth", "move"))       # SDL dummy audio in the tests
        self.assertTrue(sounds.is_open())
        seen = []

        def popen(*a, **k):
            seen.append(sounds.is_open())
            raise OSError("no mpv here")
        m = mpv.Mpv("mpv", "test")
        with mock.patch.object(mpv.subprocess, "Popen", popen):
            with self.assertRaises(OSError):
                m.start(["mpv"], os.path.join(tempfile.mkdtemp(), "s"))
        self.assertEqual(seen, [False])
        self.assertFalse(pygame.mixer.get_init())


if __name__ == "__main__":
    unittest.main()
