"""Title artwork, aspect filtering, Continue Watching and preview frames."""
import io
import os
import sys
import unittest
import urllib.parse
from unittest.mock import Mock, patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
sys.path.insert(0, os.path.dirname(__file__))

import pygame

import test_bands
import test_playback
from batoplex import anim, draw, images, inputs, overlay, plex, tokens
from batoplex.app import App
from batoplex.model import Item, Logo, Row
from batoplex.screens import Screen
from batoplex.screens.detail import DetailScreen
from batoplex.screens.episodes import EpisodeScreen
from batoplex.screens.home import HomeScreen
from batoplex.screens.menu import MenuScreen
from batoplex.screens.system import SettingsPage
from batoplex.watchlist import Watchlist
from batoplex.sources import Sources


def png(surface):
    buf = io.BytesIO()
    pygame.image.save(surface, buf, "image.png")
    return buf.getvalue()


def titles(text):
    # Poster placeholders use the same name in a smaller font.
    return [c.args[1] for c in text.call_args_list if c.args[2] in ("display", "title", "heading", "home_title")]


def mark(color="white"):
    img = pygame.Surface((320, 120), pygame.SRCALPHA)
    img.fill(color, (10, 10, 300, 100))
    return img


def movie(k, ratio):
    return {"type": "movie", "title": chr(65 + k // 100) + str(k), "ratingKey": str(k),
            "Media": [{"aspectRatio": ratio}]}


class BrowseTests(unittest.TestCase):
    def setUp(self):
        self.app = test_bands.fake_app()
        self.p = plex.PlexProvider("https://host", "token", "client", self.app.settings, "A")
        self.app.sources = Sources([self.p])
        self.app.provider_for = self.app.sources.provider_for
        self.lib = Item("6", "library", "Movies", section_id=6, server_id="A")

    def test_appearance_settings_follow_profile_and_refresh(self):
        app = self.app
        app.saved = self.assertTrue
        app.browse_filter_changed = Mock()
        page = SettingsPage(app, "appearance", "Appearance")
        page.press(inputs.OK, "choice", "four_three_only")
        page.press(inputs.OK, "choice", "title_logos")
        app.browse_filter_changed.assert_called_once_with()
        self.assertTrue(self.p.filtered())
        self.assertFalse(app.settings["title_logos"])
        app.settings.profile = "guest"
        self.assertFalse(self.p.filtered())
        self.assertTrue(app.settings["title_logos"])

    def test_watchlist_preserves_membership_and_uses_a_matching_copy(self):
        wl = Watchlist(self.app)
        wl.servers = lambda: [("A", self.p), ("B", self.p)]
        wl.titles = [{"guid": "plex://movie/test", "key": "test"}]
        for server, match in (("A", False), ("B", True)):
            wl.found[(server, "plex://movie/test")] = {
                "section": 6, "key": "3", "tile": {"title": "Film", "four_three": match}}
        self.assertEqual(wl.shown()[0].server_id, "A")
        self.app.settings["four_three_only"] = True
        self.assertEqual(wl.shown()[0].server_id, "B")
        self.assertEqual(len(wl.titles), 1)

    def test_moving_logo_keeps_the_filtered_background(self):
        bg = self.app.canvas
        logo = pygame.Surface((80, 40), pygame.SRCALPHA)
        logo.fill("white", (0, 0, 20, 40))
        for mode in ("off", "light", "normal"):
            for y in range(100):
                bg.fill("white" if y % 2 else "black", (0, y, 100, 1))
            before = pygame.image.tobytes(bg.subsurface((50, 0, 30, 100)), "RGB")
            draw.moving_logo(bg, logo, 0, 20, mode)
            self.assertEqual(before, pygame.image.tobytes(bg.subsurface((50, 0, 30, 100)), "RGB"))

    def test_logo_bounds_and_fallback(self):
        img = images.fit_logo(mark(), *tokens.LOGO)
        self.assertEqual(img.get_size(), (292, 100))
        self.assertTrue(img.get_flags() & pygame.SRCALPHA)
        for bad in (mark("black"), pygame.Surface((110, 60)),
                    pygame.Surface((100, 50), pygame.SRCALPHA), mark().subsurface((15, 15, 10, 10))):
            self.assertIsNone(images.fit_logo(bad, *tokens.LOGO))

    def test_embedded_posters_clear_the_button_hints(self):
        app = self.app
        app.settings["button_hints"] = True
        app.settings["safe"] = dict.fromkeys(tokens.SAFE, 72)
        item = self.p._item(movie(1, 1.33))
        for extra, backdrop in ((0, False), (40, True)):
            page = HomeScreen(app, rows=[Row("row", "Recent", [item])], embedded=True,
                              top_extra=extra, backdrop=backdrop)
            page.draw(app.canvas)
            self.assertLess(page._row_rect().bottom, 480 - page.safe["bottom"] - 24)

    def test_padded_logo_uses_the_space_above_the_smaller_poster(self):
        app = self.app
        movie_item = self.p._item(movie(1, 1.33))
        home = HomeScreen(app, rows=[Row("recent", "Recent", [movie_item])])
        padded = pygame.Surface((720, 200), pygame.SRCALPHA)
        padded.fill("white", (300, 80, 120, 40))
        img = images.fit_logo(padded, *tokens.LOGO)
        self.assertEqual(img.get_size(), (292, 100))
        self.assertEqual(img.get_at((150, 50)), pygame.Color("white"))
        self.assertGreater(img.get_at((150, 0)).a, 150)
        self.assertLess(img.get_at((150, 0)).r, 40)
        app.images.kept[(movie_item.logo, *tokens.LOGO)] = img
        home.draw(app.canvas)
        rect = home.logo_layer[1]
        self.assertEqual(rect.size, (199, 68))
        self.assertEqual(rect.bottom, home._geo()["title_bottom"])
        self.assertLess(rect.bottom, home._geo()["meta_y"])
        for normal, selected in zip(tokens.HOME["poster"], tokens.HOME["poster_f"]):
            self.assertAlmostEqual(selected / normal, 1.02, delta=0.005)

    @patch("batoplex.plex._request")
    def test_logo_fetch_uses_the_series_and_original_server(self, req):
        p = plex.PlexProvider("https://other", "other-token", "c", self.app.settings, "B")
        item = p._item({"type": "episode", "ratingKey": "11", "grandparentRatingKey": "7"})
        self.assertEqual(item.logo, Logo("B", "7"))
        self.assertIsNone(self.app.sources.image(item.logo, *tokens.LOGO))
        req.assert_not_called()
        self.app.sources.add(p)
        path = "/library/metadata/7/clearLogo/123"
        p.get = Mock(return_value={"Metadata": [{"Image": [{"type": "clearLogo", "url": path}]}]})
        self.app.sources.image(item.logo, *tokens.LOGO)
        p.get.assert_called_once_with("/library/metadata/7", timeout=4)
        url, headers = req.call_args.args
        self.assertEqual(headers["X-Plex-Token"], "other-token")
        self.assertTrue(url.startswith("https://other/photo/:/transcode?"))
        q = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(url).query))
        self.assertEqual((q["url"], q["format"], q["minSize"]), (path, "png", "0"))
        self.assertEqual((int(q["width"]), int(q["height"])), (720, 200))

    @patch.object(Screen, "run_bg")
    def test_pending_logo_never_flashes_the_text_title(self, worker):
        app = self.app
        film = self.p._item(movie(1, 1.33))
        for page in (HomeScreen(app, rows=[Row("recent", "Recent", [film])]),
                     DetailScreen(app, film), EpisodeScreen(app, film.id, film.title, show=film)):
            cache = app.images = images.ImageCache(app.sources, os.path.dirname(app.settings.path), workers=0,
                                                   prune_disk=False)
            with patch.object(draw, "text", wraps=draw.text) as text:
                page.draw(app.canvas)
                self.assertTrue(cache.logo_pending(film.logo))
                if isinstance(page, EpisodeScreen):
                    page.in_title = True
                    page.draw(app.canvas)
                self.assertNotIn(film.title, titles(text))
                cache._land(cache.key(film.logo, *tokens.LOGO, 1.0), images.fit_logo(mark(), *tokens.LOGO))
                self.assertTrue(page.update())
                page.draw(app.canvas)
                self.assertIsNotNone(page.logo_layer)
                self.assertNotIn(film.title, titles(text))
            cache.close()

    def test_logo_timeout_or_failure_keeps_text_until_focus_moves(self):
        app = self.app
        a, b = [self.p._item(movie(n, 1.33)) for n in (1, 2)]
        page = HomeScreen(app, rows=[Row("recent", "Recent", [a, b])])
        cache = app.images = images.ImageCache(app.sources, os.path.dirname(app.settings.path),
                                               workers=0, prune_disk=False)
        with patch.object(anim, "now", return_value=1000) as now:
            page.draw(app.canvas)
            now.return_value += tokens.LOGO_WAIT + 1
            self.assertTrue(page.update())
            with patch.object(draw, "text", wraps=draw.text) as text:
                page.draw(app.canvas)
                self.assertIn(a.title, titles(text))
            cache._land(cache.key(a.logo, *tokens.LOGO, 1.0), images.fit_logo(mark(), *tokens.LOGO))
            page.draw(app.canvas)
            self.assertIsNone(page.logo_layer)
            page.set_rows([Row("recent", "Recent", [a, b])], keep_focus=True)
            page.draw(app.canvas)
            self.assertIsNone(page.logo_layer)
            page.handle(inputs.RIGHT)
            page.draw(app.canvas)
            cache._land(cache.key(b.logo, *tokens.LOGO, 1.0), None)
            self.assertTrue(page.update())
            with patch.object(draw, "text", wraps=draw.text) as text:
                page.draw(app.canvas)
                self.assertIn(b.title, titles(text))
            page.handle(inputs.LEFT)
            page.draw(app.canvas)
            self.assertIsNotNone(page.logo_layer)
        cache.close()

    @patch.object(Screen, "run_bg")
    def test_logo_transition_and_episode_line(self, worker):
        app = self.app
        ep = self.p._item({"type": "episode", "ratingKey": "8", "grandparentRatingKey": "7",
                           "grandparentTitle": "Series", "title": "Blue Water", "index": 1,
                           "parentIndex": 1, "duration": 1200000, "viewOffset": 240000})
        home = HomeScreen(app, rows=[Row("continue", "Continue Watching", [ep])])
        app.images.kept[(ep.logo, *tokens.LOGO)] = images.fit_logo(mark(), *tokens.LOGO)
        # A cached logo must be present on the very first frame.
        home.update()
        with patch.object(draw, "text", wraps=draw.text) as txt:
            home.draw(app.canvas)
            self.assertIn("S1 E1 • Blue Water • 16m left", [c.args[1] for c in txt.call_args_list])
        self.assertEqual(home.logo_layer[1].height, 68)
        app.pre = app.canvas.copy()
        app.comp = app.canvas.copy()
        app.pg, app._mode = pygame, "normal"
        app.saver = app.trans = None
        app.stack = [home]
        app.top = home
        App._snapshot(app)
        app.top = EpisodeScreen(app, "7", "Series", focus_episode=ep)
        app.top.draw(app.canvas)
        self.assertEqual(app.top.logo_layer[1].height, 68)
        app.top.in_title = True
        app.top.draw(app.canvas)
        self.assertEqual(app.top.logo_layer[1].height, 68)
        app.base = app.canvas.copy()
        app.trans["anim"].set(0.5)
        App._compose(app, app.trans)
        self.assertNotEqual(pygame.image.tobytes(app.comp, "RGB"), pygame.image.tobytes(app.base, "RGB"))
        detail = DetailScreen(app, ep)
        detail.draw(app.canvas)
        self.assertEqual(detail.logo_layer[1].height, 68)
        app.settings["title_logos"] = False
        for page in (home, app.top, detail):
            page.draw(app.canvas)
            self.assertIsNone(page.logo_layer)

    @patch.object(Screen, "run_bg")
    def test_logo_width_does_not_change_the_resume_label(self, worker):
        ep = Item("8", "episode", "Test", show_id="7", server_id="A",
                  view_offset_ms=4114000, duration_ms=6000000)
        detail = DetailScreen(self.app, ep)
        with patch.object(draw, "text", wraps=draw.text) as txt:
            detail.draw(self.app.canvas)
        label = next(c for c in txt.call_args_list if c.args[1].startswith("Resume"))
        self.assertLessEqual(label.args[4] + label.kwargs["w"], 640 - detail.safe["right"])

    def test_logo_preserves_season_and_episode_identity(self):
        app = self.app
        ep = self.p._item({"type": "episode", "ratingKey": "8", "grandparentRatingKey": "7",
                           "grandparentTitle": "Series", "title": "Blue Water", "index": 23,
                           "parentIndex": 11, "duration": 2220000})
        ep.server_id = "B"
        app.sources.server_name = lambda sid: "Living Room Plex"
        app.images.kept[(ep.logo, *tokens.LOGO)] = images.fit_logo(mark(), *tokens.LOGO)
        home = HomeScreen(app, rows=[Row("continue", "Resume", [ep])])
        for margin in (36, 72):
            app.settings["safe"] = dict.fromkeys(tokens.SAFE, margin)
            with patch.object(draw, "text", wraps=draw.text) as txt:
                home.draw(app.canvas)
                self.assertTrue(any("S11 E23 • Blue Water" in c.args[1] for c in txt.call_args_list))
        se = Item("3", "season", "Season 3", logo=ep.logo)
        home.set_rows([Row("seasons", "Seasons", [se])])
        with patch.object(draw, "text", wraps=draw.text) as txt:
            home.draw(app.canvas)
            self.assertIn("Season 3", [c.args[1] for c in txt.call_args_list])
        home.back_ref = "A|/thumb"
        home.set_rows([])
        self.assertIsNone(home.back_ref)

    def test_season_uses_show_logo_or_show_name_above_season_label(self):
        app = self.app
        season = self.p._item({"type": "season", "ratingKey": "3", "title": "Season 1",
                               "parentRatingKey": "7", "parentTitle": "Series", "parentYear": 1998})
        home = HomeScreen(app, rows=[Row("recent", "Recently Added", [season])])
        self.assertEqual(home.menu_title, "Season 1")
        app.images.kept[(Logo("A", "7"), *tokens.LOGO)] = images.fit_logo(mark(), *tokens.LOGO)
        with patch.object(draw, "text", wraps=draw.text) as txt:
            home.draw(app.canvas)
            self.assertEqual(home.logo_layer[0], ("A", "7"))
            self.assertEqual(titles(txt), [])
            self.assertIn("Season 1 • 1998", [c.args[1] for c in txt.call_args_list])
        app.settings["title_logos"] = False
        with patch.object(draw, "text", wraps=draw.text) as txt:
            home.draw(app.canvas)
            self.assertEqual(titles(txt), ["Series"])
            self.assertIn("Season 1 • 1998", [c.args[1] for c in txt.call_args_list])

    def test_filter_offsets_and_letters_survive_empty_server_pages(self):
        raw = [movie(n, 1.33 if n in (1, 205, 217) else 1.78) for n in range(225)]

        def fetch(path, params, start, size):
            self.assertNotIn("four_three_only", params)
            return {"Metadata": raw[start:start + size], "totalSize": len(raw), "offset": start}
        self.p.get = fetch
        self.assertEqual(self.p.library_page(self.lib, "titleSort", {}, 0, 2)[1], len(raw))
        self.app.settings["four_three_only"] = True
        items, n = self.p.library_page(self.lib, "titleSort", {}, 0, 2)
        self.assertEqual(([i.id for i in items], n), (["1", "205"], 3))
        self.assertEqual(self.p.first_characters(self.lib), [("A", 1), ("C", 2)])
        self.assertEqual(self.p.library_page(self.lib, "titleSort", {}, 2, 2)[0][0].id, "217")

    def test_failed_episode_scan_keeps_other_home_rows(self):
        self.app.settings["four_three_only"] = True
        self.p.sections = [{"id": 5, "type": "show", "title": "Series"}]

        def get(path, *args, **kwargs):
            if path == "/hubs/continueWatching/items":
                return {"Metadata": [movie(1, 1.33)]}
            if path.endswith("/recentlyAdded"):
                return {"Metadata": [{"type": "show", "ratingKey": "7"}]}
            if path.endswith("/all"):
                raise plex.PlexError("offline")
            return {}
        self.p.get = get
        self.assertEqual([r.key for r in self.p.home_rows()], ["continue"])

    def test_filter_scans_when_the_first_hub_page_has_no_matches(self):
        self.app.settings["four_three_only"] = True
        self.p.sections = [{"id": 6, "type": "movie", "title": "Movies"}]
        hub = {"type": "movie", "hubIdentifier": "test", "key": "/more", "more": True,
               "Metadata": [movie(1, 1.78)], "size": 3}
        def get(path, *args, **kwargs):
            if path == "/more":
                n = kwargs["start"]
                return {"Metadata": [movie(n + 1, 1.33 if n == 2 else 1.78)]}
            return {"Hub": [hub]} if path in ("/hubs", "/hubs/sections/6") else {}
        self.p.get = get
        for rows in (self.p.home_rows(), self.p.recommended(self.lib)):
            self.assertEqual([i.id for row in rows for i in row.items], ["3"])

    def test_hub_keeps_paging_after_a_single_visible_title(self):
        self.app.settings["four_three_only"] = True
        hub = {"key": "/more", "more": True, "size": 1, "Metadata": [movie(1, 1.78)]}
        def get(path, start, size):
            end = min(start + size, 386 if start < 386 else 390)
            return {"Metadata": [movie(k, 1.33 if k >= 385 else 1.78) for k in range(start, end)],
                    "totalSize": 390}
        self.p.get = get
        row = self.p._hub_row(hub, "test", set())
        self.assertEqual([i.id for i in row.items], ["385"])
        home = HomeScreen(self.app, rows=[row])
        home.run_bg = test_playback.Runner()
        home.handle(inputs.RIGHT)
        self.assertEqual([i.id for i in row.items], ["385", "386", "387", "388", "389"])

    def test_library_missing_total_and_updated_stamp(self):
        self.app.settings["four_three_only"] = True
        self.p.sections = [{"id": 6, "type": "movie", "stamp": 1}]
        raw = [movie(k, 1.78) for k in range(200)] + [movie(201, 1.33)]
        self.p.get = lambda path, q, start, size: {"Metadata": raw[start:start + size]}
        self.assertEqual(self.p.first_characters(self.lib), [("C", 1)])
        raw.append(movie(202, 1.33))
        self.p.sections[0]["stamp"] += 1
        self.assertEqual(self.p.first_characters(self.lib), [("C", 2)])
        self.p.get = Mock(side_effect=[{"Metadata": raw[:1], "totalSize": 2}, {}])
        with self.assertRaises(plex.PlexError):
            list(self.p._pages("/items", {}))
        self.p.get = Mock(return_value={"Metadata": raw[:200]})
        with self.assertRaises(plex.PlexError):
            list(self.p._pages("/items", {}))

    def test_watchlist_checks_the_video_and_prefers_matching_local_copy(self):
        self.app.settings["four_three_only"] = True
        guid = "plex://movie/test"
        wide, narrow = [dict(movie(i, ar), guid=guid, librarySectionID=6)
                        for i, ar in enumerate([1.78, 1.33], 1)]
        self.p.get = Mock(return_value={"Metadata": [wide, narrow]})
        self.assertEqual(self.p.by_guid([guid])[guid][0], "2")
        wl = Watchlist(self.app)
        wl.servers = lambda: [("A", self.p)]
        wl.titles = [{"guid": guid, "key": "test"}]
        wl._note_item(self.p._item(wide))
        self.assertFalse(wl.shown())
        self.assertEqual(wl.shown(all_ratios=True)[0].id, "1")
        wl._note_item(self.p._item(narrow))
        self.assertEqual(wl.shown()[0].id, "2")

    @patch.object(Screen, "run_bg")
    def test_season_action_includes_hidden_episodes(self, worker):
        self.app.settings["four_three_only"] = True
        page = EpisodeScreen(self.app, "7", "Example")
        page.seasons = [Item("1", "season", "Season 1", leaf_count=2, viewed_leaf_count=1)]
        page.eps = {"1": [Item("2", "episode", "First", watched=True)]}
        self.assertIn("Mark Season as Played", dict(page.menu_items()))
        page.apply_files([{"item_id": "1", "watched": True}], exact=True)
        self.assertIn("Mark Season as Unplayed", dict(page.menu_items()))
        # App.mark_watched changes the shared episode before it reports success.
        page.eps["1"][0].watched = False
        page.apply_files([{"item_id": "2", "position_ms": 0, "watched": False}], exact=True)
        worker.call_args.args[1]([Item("1", "season", "Season 1", leaf_count=2, viewed_leaf_count=1)])
        self.assertIn("Mark Season as Played", dict(page.menu_items()))
        page.apply_files([{"item_id": "3", "position_ms": 0, "watched": True}])
        worker.call_args.args[1]([Item("1", "season", "Season 1", leaf_count=2, viewed_leaf_count=2,
                                      watched=True)])
        self.assertIn("Mark Season as Unplayed", dict(page.menu_items()))

    def test_mixed_show_and_unknown_ratio(self):
        self.app.settings["four_three_only"] = True
        eps = [dict(movie(n, ar), type="episode", grandparentRatingKey="7", parentRatingKey=str(n))
               for n, ar in enumerate((1.78, 1.33, None))]
        self.p.get = Mock(return_value={"Metadata": eps})
        rows = [dict(type="season", ratingKey=str(i), librarySectionID=5) for i in range(3)]
        rows.extend([dict(type="show", ratingKey="7", librarySectionID=5), *eps])
        self.assertEqual([(i.type, i.id) for i in self.p._browse({"Metadata": rows})],
                         [("season", "1"), ("show", "7"), ("episode", "1")])
        self.assertEqual(self.p.get.call_count, 1)
        self.assertEqual(len(self.p.browse_episodes("1")), 1)
        self.assertEqual(len(self.p.episodes("1")), 3)

    def test_remove_updates_reopened_home(self):
        item = self.p._item(movie(1, 1.33))
        def home():
            return HomeScreen(self.app, rows=[Row("continue", "Resume", [item])])
        original = home()
        original.run_bg = test_playback.Runner(sync=False)
        self.p.remove_continue = Mock()
        original._remove_continue(item)
        current = home()
        self.app.stack = [current]
        original.run_bg.run_all()
        self.assertIsNone(current.item)

    def test_remove_keeps_focus_and_restarts_an_overlapping_refresh(self):
        a, b, c = [self.p._item(movie(i, 1.33)) for i in range(3)]
        load = Mock(return_value=[Row("continue", "Resume", [b])])
        home = HomeScreen(self.app, rows=[Row("continue", "Resume", [a, b, c])], loader=load)
        home.run_bg = test_playback.Runner(sync=False)
        self.p.remove_continue = Mock()
        label = "Remove from Continue Watching"
        menu = MenuScreen(self.app, home, "Options", home.menu_items() * 5)
        self.assertGreaterEqual(menu.rect()[2] - 2 * (tokens.INSET + tokens.PANEL_PAD) - 12,
                                draw.width(label, "label"))
        dict(home.menu_items())[label]()
        home.row.focus = 1
        home.reload(keep_focus=True)
        home.run_bg._run(*home.run_bg.jobs.pop(0))
        self.assertIs(home.item, b)
        home.run_bg.run_all()
        self.assertEqual(load.call_count, 2)
        self.assertEqual(home.row.items, [b])

    @patch("batoplex.plex._request")
    def test_remove_only_from_correct_server_and_row(self, req):
        app = self.app
        other = plex.PlexProvider("https://shared", "two", "id", app.settings, "B")
        app.sources.add(other)
        a, b = self.p._item(movie(2, 1.33)), other._item(movie(2, 1.33))
        home = HomeScreen(app, rows=[Row("continue", "Continue Watching", [a, b], focus=1),
                                     Row("recent", "Recent", [b])])
        home.run_bg = test_playback.Runner()
        remove = dict(home.menu_items())["Remove from Continue Watching"]
        req.side_effect = plex.PlexError("offline")
        remove()
        self.assertIs(home.item, b)
        req.side_effect = None
        remove()
        self.assertEqual(req.call_args.args[0], "https://shared/actions/removeFromContinueWatching?ratingKey=2")
        self.assertEqual(req.call_args.kwargs["method"], "PUT")
        self.assertEqual(home.row.items, [a])
        self.assertEqual(home.rows[1].items, [b])
        self.assertFalse(b.watched)
        dict(home.menu_items())["Remove from Continue Watching"]()
        self.assertEqual(home.row.key, "recent")
        self.assertNotIn("Remove from Continue Watching", dict(home.menu_items()))


class PreviewTests(test_playback.Base):
    def test_bad_indexes_do_not_block_playback(self):
        p = plex.PlexProvider("https://host", "token", "c", {}, "A")
        full = Item("1", "movie", "Example", extra={"raw": {}})
        for indexes, expected in ((1, False), (["sd"], False), ("other, sd", True)):
            pi = p._part_info(full, {"key": "/file", "indexes": indexes}, 100, 0)
            self.assertEqual(pi.has_previews, expected)

    def test_preview_appears_and_clears_on_release(self):
        c = self.make()
        m = self.start()
        m.prop("duration", 600)
        c.tick()
        c.s.pi.has_previews, c.s.pi.part_id = True, 123
        self.p.preview = Mock(return_value=png(mark()))
        self.held.add(inputs.RIGHT)
        c.action(inputs.RIGHT)
        self.clock.t += 0.5
        c.tick()
        c.tick()
        self.p.preview.assert_called_once_with(123, 80000)
        self.assertIn(overlay.PREVIEW, c.ov.shown)
        self.held.clear()
        c.tick()
        self.assertNotIn(overlay.PREVIEW, c.ov.shown)

    def test_part_time_and_cancelled_request(self):
        c = self.make()
        self.start()
        pi = c.s.pi
        part = test_playback.PlayInfo("x", {}, part_id=3, has_previews=True, offset_s=30)
        pi.part_at = lambda target: part
        c.duration_s, c.scrub = 60, {"target": 42}
        self.p.preview = Mock(return_value=png(mark()))
        self.runner.sync = False
        for _ in range(4):
            self.assertIsNone(c._preview(c.s, overlay))
        c.scrub = {"target": 15}
        self.runner.run_all()
        c._drain()
        self.p.preview.assert_called_once_with(3, 12000)
        self.assertNotIn("frame", c.scrub)

    def test_unavailable_preview_stops_requests_and_keeps_the_bar(self):
        c = self.make()
        self.start()
        self.p.preview = Mock(return_value=b"invalid")
        self.held.add(inputs.RIGHT)
        c.action(inputs.RIGHT)
        self.clock.t += 0.5
        c.tick()
        self.p.preview.assert_not_called()
        c.s.pi.has_previews, c.s.pi.part_id = True, 7
        for _ in range(4):
            c.tick()
        self.assertEqual(self.p.preview.call_count, 1)
        self.assertNotIn(overlay.PREVIEW, c.ov.shown)
        self.assertIn(overlay.BAR, c.ov.shown)

    def test_preview_edges_stay_inside_calibration(self):
        safe = dict.fromkeys(tokens.SAFE, 72)
        for t in (0, 50, 100):
            for bar in (True, False):
                r = pygame.Rect(overlay.preview_rect(safe, bar, t, 100))
                self.assertTrue(pygame.Rect(72, 72, 496, 336).contains(r))
                self.assertEqual(r.y % 2, 0)
