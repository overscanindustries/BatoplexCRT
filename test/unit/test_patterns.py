import os
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

os.environ.setdefault("BATOPLEX_HOME", tempfile.mkdtemp())
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame

from batoplex import draw, inputs, tokens
from batoplex.screens import patterns


def pixels(surface):
    return pygame.image.tobytes(surface, "RGB")


class TestSignals(unittest.TestCase):
    def setUp(self):
        self.image = pygame.Surface((640, 480))

    def rgb(self, x, y):
        return self.image.get_at((x, y))[:3]

    def test_every_variant_replaces_all_pixels_in_both_fields(self):
        for pattern in patterns.PATTERNS:
            for v in range(max(1, len(pattern.variants))):
                with self.subTest(name=pattern.name, variant=v):
                    self.image.fill((1, 2, 3))
                    pattern.render(self.image, v)
                    first = pixels(self.image)
                    self.image.fill((4, 5, 6))
                    pattern.render(self.image, v)
                    self.assertTrue(first == pixels(self.image))
                    rows = [first[i:i + 1920] for i in range(0, len(first), 1920)]
                    self.assertTrue(rows[::2] == rows[1::2])

    def test_classic_grid_all_cells_and_borders(self):
        patterns.grid240(self.image, 0)
        for y in range(0, 480, 16):
            for x in range(0, 640, 16):
                edge = x in (0, 624) or y in (0, 464)
                color = (255, 0, 0) if edge else (255, 255, 255)
                self.assertEqual(self.rgb(x + 8, y + 8), color)
                self.assertEqual(self.rgb(x + 9, y + 9), color)
                self.assertEqual(self.rgb(x + 4, y + 4), (0, 0, 0))
                self.assertEqual(self.rgb(x, y + 4), color)
                self.assertEqual(self.rgb(x + 4, y), color)
        for point in ((0, 0), (639, 0), (0, 479), (639, 479)):
            self.assertEqual(self.rgb(*point), (255, 0, 0))

    def test_monoscope_center_square_and_circles(self):
        patterns.monoscope(self.image, 0)
        red = pygame.mask.from_threshold(self.image, (255, 0, 0), (1, 1, 1, 255))
        first, *others = red.get_bounding_rects()
        self.assertEqual(pygame.Rect(128, 48, 384, 384),
                         first.unionall(others))
        for cx, cy, radius in ((320, 240, 176), (72, 72, 48), (568, 72, 48),
                               (72, 408, 48), (568, 408, 48)):
            for point in ((cx, cy), (cx - radius, cy), (cx, cy + radius - 1)):
                self.assertEqual(self.rgb(*point), (255, 255, 255))

    def test_black_and_white_references(self):
        patterns.pluge(self.image, 0)
        for x, level in ((0, 0), (48, 20), (112, 10), (176, 5), (200, 0)):
            self.assertEqual(self.rgb(x, 200), (level,) * 3)
        self.assertTrue(pixels(self.image) == pixels(pygame.transform.flip(self.image, True, False)))
        self.assertEqual([self.rgb(320, y)[0] for y in (100, 180, 260, 340)], [255, 191, 128, 64])
        patterns.white_level(self.image, 0)
        for x, level in ((0, 0), (170, 255), (200, 235), (300, 245), (400, 250), (470, 255)):
            self.assertEqual(self.rgb(x, 200), (level,) * 3)

    def test_gray_ramp_and_steps(self):
        patterns.ramp(self.image, 0)
        for x in range(512):
            self.assertEqual(self.rgb(64 + x, 128), (x // 2,) * 3)
        self.assertEqual([self.rgb(80 + 48 * i, 360)[0] for i in range(11)],
                         [0, 26, 51, 76, 102, 128, 153, 178, 204, 230, 255])

    def test_color_bars_and_blue_only_match(self):
        patterns.smpte(self.image, 0)
        expected = [(191, 191, 191), (191, 191, 0), (0, 191, 191), (0, 191, 0),
                    (191, 0, 191), (191, 0, 0), (0, 0, 191)]
        for x in range(640):
            self.assertEqual(self.rgb(x, 319), expected[(2 * x + 1) * 7 // 1280])
            self.assertEqual(self.rgb(x, 319)[2], self.rgb(x, 320)[2])
        self.assertEqual([self.rgb(x, 360)[0] for x in (160, 470, 500, 530)], [255, 0, 5, 10])

    def test_sharpness_uses_black_on_gray(self):
        patterns.sharpness(self.image, 0)
        for point in ((10, 16), (64, 36), (320, 240)):
            self.assertEqual(self.rgb(*point), (0, 0, 0))
        self.assertEqual(self.rgb(10, 30), (128, 128, 128))


class TestNavigation(unittest.TestCase):
    def setUp(self):
        pygame.font.init()
        self.stack = []
        self.settings = {"safe": dict.fromkeys(tokens.SAFE, tokens.CAL_MAX),
                         "button_hints": False, "flicker_filter": "normal"}
        self.app = SimpleNamespace(settings=self.settings, push=self.stack.append, pop=self.stack.pop)
        self.menu = patterns.PatternsScreen(self.app)
        self.stack.append(self.menu)
        self.screen = pygame.Surface((tokens.MODE_W, tokens.MODE_H))

    def open_test(self, renderer):
        self.menu.focus = next(i for i, p in enumerate(patterns.PATTERNS) if p.render is renderer)
        self.menu.handle(inputs.OK)
        return self.stack[-1]

    def test_list_help_back_and_focus(self):
        self.assertEqual([r[2] for r in self.menu.rows if r[0] == "head"],
                         ["Geometry", "Levels", "Color", "Detail"])
        self.assertEqual(len(patterns.PATTERNS), 9)
        self.assertIs(patterns.PATTERNS[0].render, patterns.grid240)
        for i, pattern in enumerate(patterns.PATTERNS):
            self.menu.draw(self.screen)
            top = self.menu.top
            self.menu.handle(inputs.OK)
            viewer = self.stack[-1]
            self.assertIs(viewer.pattern, pattern)
            self.assertEqual(viewer.filter_override, "off")
            viewer.draw(self.screen)
            self.assertTrue(pixels(self.screen.subsurface((0, 0, 640, 480))) == pixels(viewer.image))
            for close in (inputs.OK, inputs.BACK):
                viewer.handle(inputs.OK)
                viewer.handle(inputs.RIGHT)
                viewer.draw(self.screen)
                self.assertTrue(viewer.help_open)
                self.assertEqual(viewer.variant, 0)
                self.assertFalse(viewer.update())
                viewer.handle(close)
                self.assertFalse(viewer.help_open)
            viewer.handle(inputs.Y)
            self.assertEqual(viewer.filter_override, "off")
            viewer.handle(inputs.BACK)
            self.assertIs(self.stack[-1], self.menu)
            self.assertEqual((self.menu.focus, self.menu.top), (i, top))
            self.menu.handle(inputs.DOWN)
        self.assertGreater(self.menu.top, 0)
        self.menu.handle(inputs.BACK)
        self.assertFalse(self.stack)

    def test_help_fits_largest_margins(self):
        width = 640 - 2 * tokens.CAL_MAX
        for p in patterns.PATTERNS:
            self.assertLessEqual(draw.width(p.controls("OK"), "small"), width)
            for paragraph in (p.expected, p.adjustment):
                lines = draw.wrap(paragraph, "small", width - 2 * tokens.INSET, 2)
                self.assertEqual(" ".join(lines), paragraph)

    def test_purity_fills_even_the_spare_column_and_wraps(self):
        viewer = self.open_test(patterns.purity)
        for color in ((255, 255, 255), (255, 0, 0), (0, 255, 0), (0, 0, 255)):
            viewer.draw(self.screen)
            self.assertTrue(pixels(self.screen) == bytes(color) * (641 * 480))
            self.assertEqual(viewer.filter_override, "off")
            viewer.handle(inputs.RIGHT)
        self.assertEqual(viewer.variant, 0)
        viewer.handle(inputs.LEFT)
        self.assertEqual(viewer.variant, 3)

    def test_filter_preview_changes_only_horizontal_detail_and_expires_label(self):
        viewer = self.open_test(patterns.fine)
        ff = draw.FlickerFilter(self.screen.get_size())
        levels = []
        for mode in ("off", "light", "normal"):
            self.assertEqual(viewer.filter_override, mode)
            viewer.draw(self.screen)
            filtered = ff.full(self.screen, viewer.filter_override)
            levels.append(filtered.get_at((400, 264))[0])
            self.assertEqual(filtered.get_at((520, 100))[0], 255)
            self.assertEqual(filtered.get_at((521, 100))[0], 0)
            viewer.handle(inputs.RIGHT)
            self.assertTrue(viewer.label_until)
            with patch("batoplex.screens.patterns.time.monotonic", return_value=viewer.label_until):
                self.assertTrue(viewer.update())
                self.assertFalse(viewer.update())
        self.assertGreater(levels[0], levels[1])
        self.assertGreater(levels[1], levels[2])
        viewer.handle(inputs.LEFT)
        self.assertEqual(viewer.filter_override, "normal")
        viewer.handle(inputs.BACK)
        self.assertEqual(self.open_test(patterns.fine).filter_override, "off")
        self.assertEqual(self.settings["flicker_filter"], "normal")


if __name__ == "__main__":
    unittest.main()
