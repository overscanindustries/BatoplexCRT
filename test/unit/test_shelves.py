"""Home layout, selection and scrolling on the 480-line canvas."""
import unittest
from unittest.mock import patch

import pygame
import test_bands

from batoplex import anim, draw, images, inputs, tokens
from batoplex.model import Item, Logo
from batoplex.screens import Screen, poster_gain, shelves
from batoplex.screens.library import GridScreen, LibraryScreen
from batoplex.screens.home import HomeScreen


class HomeLayoutTests(unittest.TestCase):
    def setUp(self):
        self.app = test_bands.fake_app()
        self.page = HomeScreen(self.app, rows=test_bands.home_rows())

    def test_default_preview_and_safe_area(self):
        g = shelves.geometry(tokens.SAFE, False)
        self.assertEqual((g["title_bottom"] - g["title_min_top"], g["preview"]), (80, 32))
        for top in range(36, 73, 4):
            for bottom in range(36, 73, 4):
                for hints in (True, False):
                    safe = dict(tokens.SAFE, top=top, bottom=bottom)
                    g = shelves.geometry(safe, hints)
                    self.assertGreaterEqual(g["title_bottom"] - top, 56)
                    self.assertGreaterEqual(g["end"], g["bottom"] + tokens.FOCUS_KEYLINE)
                    self.assertLessEqual(g["end"], 480 - bottom - (32 if hints else 0))
                    self.assertTrue(all(n % 2 == 0 for n in g.values()))
                    if g["preview"]:
                        self.assertGreaterEqual(g["preview"], 20)

    def test_same_visible_left_edge_for_different_shapes(self):
        for width in (100, 300, 500, 650, 900):
            logo = pygame.Surface((width + 70, 130), pygame.SRCALPHA, 32)
            logo.fill("white", (60, 10, width, 100))
            fitted = images.fit_logo(logo, *tokens.LOGO)
            y = fitted.get_height() // 2
            self.assertEqual(next(x for x in range(fitted.get_width()) if fitted.get_at((x, y)).r > 200), 2)
            self.assertEqual(fitted.get_height() % 2, 0)

    def test_tall_and_wide_logos_share_a_baseline(self):
        for ratio in (1, 2, 3, 5, 7, 9):
            logo = pygame.Surface((ratio * 100, 100), pygame.SRCALPHA)
            logo.fill("white")
            ref = self.page.item.logo = Logo("A", str(ratio))
            img = images.fit_logo(logo, *tokens.LOGO)
            self.app.images.kept[(ref, *tokens.LOGO)] = img
            self.page.draw(self.app.canvas)
            rect = self.page.logo_layer[1]
            self.assertEqual((rect.x, rect.bottom), (40, 116))
            self.assertEqual(rect.h if ratio <= 5 else rect.w, 68 if ratio <= 5 else 344)
            self.assertAlmostEqual(rect.w / img.get_width(), rect.h / img.get_height(), delta=0.05)

    def test_episode_name_when_only_the_logo_identifies_the_series(self):
        episode = Item("ep", "episode", "Pilot", season_index=1, index=1, duration_ms=1200000)
        self.assertEqual(shelves.information(episode, 360, True), "S1 E1 • Pilot • 20m")
        self.assertNotIn("Pilot", shelves.information(episode, 360, False))

    def test_one_frame_and_no_chrome(self):
        page = self.page
        page.row.title = "Recently Added in Movies"
        page.item.content_rating = "Not Rated"
        page.item.server_id = "B"
        page.row.focus = 1
        with patch.object(draw, "text", wraps=draw.text) as labels, \
                patch.object(draw, "home_frame", wraps=draw.home_frame) as focus, \
                patch.object(draw, "home_poster", wraps=draw.home_poster) as posters:
            page.draw(self.app.canvas)
            visible = [(c.args[1], c.args[2]) for c in labels.call_args_list]
            self.assertIn(("Recently Added Movies", "home_row"), visible)
            self.assertIn(("Recently Added Music", "home_row"), visible)
            self.assertIn(("1991 • 1h 40m", "small"), visible)
            self.assertFalse(any("Home" == text or "Server" in text or "/" in text for text, _ in visible))
            self.assertEqual(focus.call_count, 1)
            self.assertEqual(focus.call_args.args[1].x, page.safe["left"])
            self.assertIs(posters.call_args_list[0].args[1], page.item)
            self.assertEqual(posters.call_args_list[0].args[2].size, (114, 172))
            self.assertEqual(posters.call_args_list[1].args[2].size, (112, 168))

    def test_row_motion_and_last_row(self):
        page = self.page
        page.rows[1].focus = 2
        page.rows = page.rows[:2]
        before = page._geo()
        with patch.object(draw, "home_poster", wraps=draw.home_poster) as posters:
            page.draw(self.app.canvas)
            self.assertIn(page.rows[1].items[2], [c.args[1] for c in posters.call_args_list])
        page.handle(inputs.DOWN)
        self.assertGreater(page.scroll.value, 0)
        self.assertIs(page.item, page.rows[1].items[2])
        anim.tick(anim.now() / 1000 + 1)
        page.update()
        self.assertEqual(page.scroll.value, 0)
        self.assertEqual(page._geo(), before)
        with patch.object(draw, "text", wraps=draw.text) as labels:
            page.draw(self.app.canvas)
            self.assertEqual([c.args[1] for c in labels.call_args_list if c.args[2] == "home_row"],
                             [page.row.title])
        page.handle(inputs.DOWN)
        self.assertEqual(page.r, 1)

    def test_no_unplayed_corner_but_progress_remains(self):
        r = pygame.Rect(40, 40, 112, 168)
        img = pygame.Surface(r.size)
        img.fill("white")
        s = self.app.canvas
        draw.home_poster(s, self.page.item, r, img)
        self.assertEqual(s.get_at((r.right - 8, r.top + 8)), pygame.Color("white"))
        self.assertNotEqual(s.get_at(r.topleft), pygame.Color("white"))
        self.page.item.view_offset_ms = 3000000
        draw.home_poster(s, self.page.item, r, img)
        self.assertEqual(s.get_at((r.left + 16, r.bottom - 10))[:3], tokens.C["accent"])

    def test_only_video_posters_get_the_lighter_dimming(self):
        for kind in ("movie", "show", "episode", "season", "collection"):
            item = Item("1", kind, "Title")
            self.assertGreater(poster_gain(item), tokens.GAIN["unfocused"])
            self.assertLess(poster_gain(item), poster_gain(item, True))
            self.assertEqual(poster_gain(item, True), tokens.GAIN["art"])
        for kind in ("artist", "album", "person", "clip"):
            self.assertEqual(poster_gain(Item("2", kind, "Title")), tokens.GAIN["unfocused"])

    def test_white_backdrop_fades_from_title_to_unshaded_art(self):
        art = pygame.Surface((tokens.MODE_W, tokens.BACKDROP[1]))
        art.fill("white")
        plate = draw.browse_backdrop(art)
        values = [plate.get_at((x, 100)).r for x in range(tokens.CANVAS_W)]
        self.assertLess(values[40], 60)
        self.assertLess(values[320], 120)
        self.assertEqual(values[560:], [255] * 80)
        self.assertTrue(all(-1 <= b - a <= 3 for a, b in zip(values, values[1:])))

    def test_long_line_gains_an_outline_where_the_art_gets_brighter(self):
        ramp = tokens.HOME["outline_ramp"]
        shade = pygame.Surface((360, 24), pygame.SRCALPHA)
        shade.fill((24, 24, 24, 200))
        for margin in (40, 72):
            result = draw._ramp_outline(shade, margin, ramp)
            self.assertEqual(result.get_at((0, 12)).a, 0)
            self.assertAlmostEqual(result.get_at((270 - margin, 12)).a, 100, delta=1)
            self.assertEqual(result.get_at((330 - margin, 12)).a, 200)
            self.assertEqual(shade.get_at((0, 12)).a, 200)

    def test_backdrop_tint_and_empty_art(self):
        art = pygame.Surface((641, 360))
        art.fill((213, 66, 149))
        plate = draw.browse_backdrop(art)
        r, g, b, _ = plate.get_at((500, 420))
        self.assertGreater(r, b)
        self.assertGreater(b, g)
        self.assertGreater(plate.get_at((500, 100)).r, plate.get_at((40, 100)).r)
        page = self.page
        page.item.art = ""
        anim.tick(anim.now() / 1000 + 1)
        self.assertFalse(page.update())
        page.draw(self.app.canvas)
        self.assertIsNone(page.back_ref)
        self.assertFalse(page.update())

    def test_failed_art_clears_previous_backdrop_and_recovers(self):
        page = self.page
        cache = self.app.images = images.ImageCache(self.app.sources, self.app.settings.path.rsplit("/", 1)[0],
                                                    workers=0, prune_disk=False)
        self.addCleanup(cache.close)
        args = (page.item.art, tokens.MODE_W, tokens.BACKDROP[1], tokens.GAIN["backdrop"])
        page.back_ref = "old"
        page.back_cur = draw.browse_backdrop(None)
        anim.tick(anim.now() / 1000 + 1)
        cache._land(cache.key(*args), None)
        self.assertTrue(page.update())
        self.assertIsNone(page.back_ref)
        cache._land(cache.key(*args), pygame.Surface(args[1:3]))
        self.assertFalse(cache.failed_image(*args))
        page.update()
        self.assertEqual(page.back_ref, page.item.art)


class VideoLibraryTests(unittest.TestCase):
    def setUp(self):
        self.app = test_bands.fake_app()
        self.app.sources.recommended = lambda lib: test_bands.home_rows()

    def library(self, tab):
        self.app.lib_tabs[("A", 1)] = tab
        with patch.object(Screen, "run_bg", lambda _, fn, done, fail=None: done(fn())):
            return LibraryScreen(self.app, Item("1", "library", "Movies", section_id=1, server_id="A"))

    def test_recommended_tab_and_poster_never_both_have_focus(self):
        page = self.library(0)
        g = page.view._geo()
        self.assertEqual((g["title_min_top"], g["title_bottom"], g["preview"]), (72, 140, 20))
        with patch.object(draw, "home_frame", wraps=draw.home_frame) as frame:
            page.draw(self.app.canvas)
            self.assertEqual(frame.call_count, 1)
            page.handle(inputs.UP)
            self.assertTrue(page.in_tabs)
            page.draw(self.app.canvas)
            self.assertEqual(frame.call_count, 1)
            page.handle(inputs.DOWN)
            page.draw(self.app.canvas)
            self.assertEqual(frame.call_count, 2)

    def test_video_tabs_use_music_font_and_positions(self):
        for margin in (40, 72):
            self.app.settings["safe"] = dict.fromkeys(tokens.SAFE, margin)
            positions = []
            for kind in ("artist", "movie", "show"):
                self.app.sources.section_type = lambda lib: kind
                page = self.library(0)
                with patch.object(draw, "text", wraps=draw.text) as labels:
                    page.draw(self.app.canvas)
                tabs = [c.args for c in labels.call_args_list if c.args[1] in page.tabs]
                self.assertEqual([a[1] for a in tabs], list(page.tabs))
                self.assertTrue(all(a[2] == "small" and a[5] == margin for a in tabs))
                positions.append([a[4] for a in tabs])
            self.assertEqual(positions[1], positions[0][:4])
            self.assertEqual(positions[2], positions[0][:4])

    def test_recommended_safe_area_with_tabs(self):
        for top in range(36, 73, 4):
            for bottom in range(36, 73, 4):
                for hints in (False, True):
                    safe = dict(tokens.SAFE, top=top, bottom=bottom)
                    g = shelves.geometry(safe, hints, 36)
                    self.assertGreaterEqual(g["title_bottom"] - g["title_min_top"], 28)
                    self.assertGreaterEqual(g["end"], g["bottom"] + tokens.FOCUS_KEYLINE)
                    self.assertLessEqual(g["end"], 480 - bottom - (32 if hints else 0))
                    self.assertGreaterEqual(g["label_y"] - g["meta_y"], tokens.TYPE["small"][2])

    def test_episode_name_and_series_fit_with_maximum_margins_and_hints(self):
        self.app.settings["safe"] = dict.fromkeys(tokens.SAFE, 72)
        self.app.settings["button_hints"] = True
        page = self.library(0)
        episode = Item("ep", "episode", "Pilot", show_title="Series", season_index=1, index=2,
                       duration_ms=1200000)
        page.view.row.items[0] = episode
        with patch.object(draw, "text", wraps=draw.text) as labels:
            page.draw(self.app.canvas)
            shown = [c.args[1] for c in labels.call_args_list]
            self.assertIn("Series", shown)
            self.assertIn("S1 E2 • Pilot • 20m", shown)

    def test_library_and_collections_use_home_gaps_between_four_posters(self):
        self.app.sources.collections = lambda lib, start, size: (test_bands.ITEMS[:8], 8)
        for tab, size in ((1, (117, 176)), (2, (125, 180))):
            page = self.library(tab)
            with patch.object(draw, "home_poster", wraps=draw.home_poster) as posters:
                page.draw(self.app.canvas)
            cells = [c.args[2] for c in posters.call_args_list]
            self.assertEqual([r.size for r in cells[:4]], [size] * 4)
            self.assertEqual([cells[i + 1].left - cells[i].right for i in range(3)],
                             [tokens.HOME["gap"]] * 3)
            self.assertEqual(len([r for r in cells if r.top == cells[0].top]), 4)
            self.assertLessEqual(cells[3].right, 640 - page.safe["right"])
            page.handle(inputs.DOWN)
            self.assertEqual(page.view.focus, 4)
            self.assertEqual(cells[7].bottom - page.view._target(), 480 - page.safe["bottom"])

    def test_open_collection_shows_two_complete_rows(self):
        self.app.sources.collection_items = lambda item, start, size: (test_bands.ITEMS[:8], 8)
        lib = self.library(1).lib
        with patch.object(Screen, "run_bg", lambda _, fn, done, fail=None: done(fn())):
            page = GridScreen(self.app, lib, "Films", collection=Item("2", "collection", "Films"))
        g = page.grid.geo()
        self.assertEqual((g["pw"], g["gap"]), (125, tokens.HOME["gap"]))
        self.assertLessEqual(g["top_a"] + g["pitch"] + g["ph"], g["y1"])

    def test_video_sort_reclaims_the_width_of_the_alphabet_bar(self):
        view = self.library(1).view
        for key, width in (("titleSort", 117), ("year", 125), ("titleSort", 117)):
            view.sort["key"] = key
            g = view.geo()
            self.assertEqual((g["pw"], g["gap"]), (width, tokens.HOME["gap"]))
            self.assertLessEqual(g["clip_top"] + g["pitch"] + g["ph"], g["y1"])

    def test_video_grid_keeps_the_focused_row_visible(self):
        view = self.library(1).view
        for margin in (36, 56, 72):
            for hints in (False, True):
                self.app.settings["button_hints"] = hints
                self.app.settings["safe"] = dict(tokens.SAFE, top=margin, bottom=margin)
                g = view.geo()
                self.assertEqual(g["top_a"], margin + 80)
                if margin == 36 and not hints:
                    self.assertLess(g["top_a"] + g["pitch"], g["y1"])
                    self.assertLessEqual(g["clip_top"] + g["pitch"] + g["ph"], g["y1"])
                for row in range(4):
                    view.focus = row * view.L["cols"]
                    y = g["top_a"] + row * g["pitch"] - view._target()
                    self.assertGreaterEqual(y, g["clip_top"])
                    self.assertLessEqual(y + g["ph"], g["y1"])

    def test_tab_focus_suppresses_the_letter_rail_highlight(self):
        page = self.library(1)
        page.view.zone = "rail"
        page.in_tabs = True
        with patch.object(draw, "focus_fill", wraps=draw.focus_fill) as fills:
            page.draw(self.app.canvas)
            self.assertEqual(fills.call_count, 1)
            self.assertEqual(fills.call_args.args[1][1], page.safe["top"])

    def test_long_filter_and_sort_stay_inside_the_toolbar(self):
        self.app.settings["safe"] = dict.fromkeys(tokens.SAFE, 72)
        page = self.library(1)
        view = page.view
        view.filters = {"genre": "1"}
        view.filter_label = "Genre: Science Fiction"
        view.sort["title"] = "Originally Available At"
        with patch.object(draw, "rounded", wraps=draw.rounded) as rect, \
                patch.object(draw, "text", wraps=draw.text) as text:
            view._video_toolbar(self.app.canvas, view.geo())
            filt, sort = [pygame.Rect(c.args[2]) for c in rect.call_args_list]
            self.assertEqual(filt.right, 640 - 72)
            self.assertEqual(sort.right + tokens.BTN_GAP, filt.left)
            title = text.call_args_list[-1]
            self.assertEqual(title.args[1], "Title 0 • 2000")
            self.assertLess(title.args[4] + title.kwargs["w"], sort.left)
