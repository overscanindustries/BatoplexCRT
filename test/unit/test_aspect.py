import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(__file__))
os.environ.setdefault("BATOPLEX_HOME", tempfile.mkdtemp())

from batoplex import aspect  # noqa: E402


class TestAspect(unittest.TestCase):
    def test_full_picture_and_invalid_inputs(self):
        self.assertEqual(aspect.panscan("full", 2.39), 0)
        self.assertEqual(aspect.panscan("bogus", 16 / 9), 0)
        self.assertEqual(aspect.panscan("fill", 0), 0)

    def test_half_the_width_lost_at_fill(self):
        for screen in (1.2, 4 / 3, 1.48):
            for source in (16 / 9, 1.85, 2.39):
                self.assertEqual(aspect.panscan("fill", source, screen), 1)
                p = aspect.panscan("partial", source, screen)
                scale = 1 + p * (source / screen - 1)
                self.assertAlmostEqual(1 - 1 / scale, (1 - screen / source) / 2)

    def test_native_picture_is_independent_of_calibration(self):
        for mode, _ in aspect.MODES:
            for screen in (1.2, 4 / 3, 1.48):
                for source in (4 / 3, 1.333333, 1.37, 1.4):
                    self.assertEqual(aspect.panscan(mode, source, screen), 0)

    def test_invalid_calibration_cannot_break_the_video_area(self):
        self.assertEqual(aspect.normalize(None), aspect.CALIBRATION)
        cal = aspect.normalize({"square": 0, "top": 119, "bottom": "x", "left": -2})
        self.assertGreater(aspect.pixel_ratio(cal), 0)
        self.assertEqual(aspect.video_rect(cal), (0, 72, 641, 408))

    def test_mpv_truncation_preserves_edges(self):
        import struct
        for n in range(0, 73, 4):
            cal = dict(aspect.CALIBRATION, left=n, top=n, right=n, bottom=n)
            ratios = aspect.margin_ratios(aspect.video_rect(cal))
            for edge, ratio in ratios.items():
                size = 641 if edge in ("left", "right") else 480
                single = struct.unpack("f", struct.pack("f", ratio))[0]
                self.assertEqual(int(single * size), n + int(edge == "right" and n > 0))
