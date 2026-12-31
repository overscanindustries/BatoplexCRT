"""Plex server selection, Watchlist paging, artwork and video in multiple files."""
import os
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, os.path.dirname(__file__))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import test_playback

from batoplex import config, inputs, plex
from batoplex.app import App
from batoplex.images import ImageCache
from batoplex.model import Item
from batoplex.screens import Screen
from batoplex.screens.episodes import EpisodeScreen
from batoplex.screens.system import ServersScreen
from batoplex.screens.watchlist import watch_letters, watch_sort
from batoplex.sources import Sources


class ServerTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.folder = directory.name
        app = self.app = App.__new__(App)
        app.settings = config.Settings(os.path.join(self.folder, "settings.json"))
        app.secrets = config.Secrets(os.path.join(self.folder, "auth.json"))
        app.secrets.set(server_id="H", server_url="https://home", server_token="one",
                        server_name="Home", user_token="account")
        self.home = plex.PlexProvider("https://home", "one", "client", app.settings, "H")
        self.other = plex.PlexProvider("https://other", "two", "client", app.settings, "O")
        app.sources = Sources([self.home])
        app.push, app.toast, app.images = Mock(), Mock(), Mock()
        app.src_gen = 1
        app.watch_visible = lambda: False

    @patch.object(Screen, "run_bg")
    def test_season_uses_its_own_server(self, _worker):
        self.app.sources.add(self.other)
        season = self.other._item({"type": "season", "ratingKey": "5", "parentRatingKey": "4"})
        self.app.open_item(season)
        view = self.app.push.call_args.args[0]
        self.assertIs(view.prov, self.other)
        self.assertEqual(view.show_item().server_id, "O")

    def test_offline_playlist_links_do_not_fall_back_to_home(self):
        self.app.go_to_show(Item("1", "episode", "Pilot", show_id="4", server_id="O"))
        self.app.open_album_of(Item("2", "track", "Track", album_id="5", server_id="O"))
        self.app.open_item(Item("3", "season", "Season", show_id="4", server_id="O"))
        self.app.push.assert_not_called()
        self.assertEqual(self.app.toast.call_count, 3)

    def test_manual_home_selection_preserves_both_server_records(self):
        auth = self.app.secrets
        auth.v["servers"]["O"] = {"owned": False, "url": "https://old"}
        auth.set(server_url="https://other", server_token="two", server_id="O")
        saved = config.Secrets(auth.path)
        self.assertEqual(saved.get("server_id"), "O")
        self.assertEqual(saved.v["servers"]["H"]["token"], "one")
        self.assertEqual(saved.home(), {"owned": False, "url": "https://other", "token": "two"})

    @patch.object(Screen, "run_bg")
    def test_episode_screen_retry_waits_for_the_original_server(self, worker):
        show = Item("4", "show", "Show", server_id="O")
        screen = EpisodeScreen(self.app, show.id, show.title, show=show)
        self.assertEqual(screen.error, "Server offline")
        worker.assert_not_called()
        self.app.sources.add(self.other)
        screen.retry()
        self.assertIs(screen.prov, self.other)
        worker.assert_called_once()

    def test_new_server_changes_pending_button_identity(self):
        screen = ServersScreen(self.app)
        screen.handle(inputs.DOWN)
        reconnect = screen.focus_identity()
        self.app.sources.add(self.other)
        self.assertNotEqual(screen.focus_identity(), reconnect)

    def test_manual_retry_updates_home_without_adding_a_duplicate(self):
        app = self.app
        app.lineup, app.watchlist, app.saver = Mock(), Mock(), None
        app.post = lambda callback: callback()
        screen = ServersScreen(app)
        app.stack = [screen]
        app._pick_server = Mock(return_value="https://new")
        server = {"name": "Home", "id": "H", "token": "new"}
        with patch("batoplex.app.threading.Thread", side_effect=lambda target, args=(), **kw:
                   Mock(start=lambda: target(*args))), patch("batoplex.app.load_sections"), \
                patch.object(plex, "discover_servers", return_value=[server]):
            app._connect_others()
            app._pick_server.assert_not_called()
            screen.handle(inputs.DOWN)
            screen.handle(inputs.OK)
        self.assertEqual(app.sources.order, ["H"])
        self.assertEqual(app.sources.home.base, "https://new")
        self.assertEqual(config.Secrets(app.secrets.path).get("server_token"), "new")

    def test_empty_sections_complete_initial_setup_only_on_success(self):
        self.home.get = Mock(side_effect=[{}, {"size": 1, "Directory": []}, {"size": 0}, {"Directory": [
            {"key": "1", "type": "movie", "title": "Films"}]}])
        for _ in range(2):
            with self.assertRaises(plex.PlexError):
                self.home.load_sections()
            self.assertIsNone(self.home.libraries(cached=True))
        self.home.load_sections()
        self.app.sources.pinned(self.app.settings)
        self.assertEqual(len(self.home.libraries()), 1)
        self.assertEqual(self.app.sources.pinned(self.app.settings), [])

    def test_watchlist_uses_all_pages_and_rejects_repeats(self):
        guids = ["plex://movie/one", "plex://movie/two"]
        pages = [{"size": 1, "totalSize": 2, "Metadata": [
            {"type": "movie", "ratingKey": str(n), "guid": guid, "librarySectionID": 1}]}
                 for n, guid in enumerate(guids, 1)]
        self.home.get = Mock(side_effect=pages)
        self.assertEqual(list(self.home.by_guid(guids)), guids)
        self.assertEqual(self.home.get.call_args.kwargs["start"], 1)
        self.home.get = Mock(return_value=pages[0])
        with self.assertRaises(plex.PlexError):
            self.home.by_guid(guids)

    def test_watchlist_rail_matches_title_order(self):
        items = [Item(s, "movie", s) for s in ("Alpha", "Zebra", "Été", "9")]
        for desc in (False, True):
            ordered = watch_sort(items, "title", desc)
            for letter in ("A", "Z"):
                offset = plex.letter_offset(watch_letters(ordered), letter, desc=desc)
                self.assertTrue(ordered[offset].title.startswith(letter))

    def test_forget_ignores_pending_decode_and_accepts_new_request(self):
        cache = ImageCache(self.app.sources, self.folder, workers=0, prune_disk=False)
        self.addCleanup(cache.close)
        ref = "H|/playlists/77/composite"
        cache.prefetch(ref, 16, 16)
        old = cache.q.pop()
        cache.ready.append((old, b"old", None, False))
        cache.forget(ref)
        cache.prefetch(ref, 16, 16)
        with patch("pygame.image.load") as decode:
            cache.pump(budget_s=1)
            decode.assert_not_called()
        self.assertNotIn(old, cache.pending)
        self.assertIn(cache.key(ref, 16, 16, 1), cache.pending)


class MultipartTests(test_playback.Base):
    def setUp(self):
        self.parts = [{"key": "/first", "duration": 60000}, {"key": "/second", "duration": 60000}]
        self.data = {"ratingKey": "1", "type": "movie", "duration": 120000, "title": "Film",
                     "Media": [{"Part": self.parts}]}
        p = plex.PlexProvider("https://home", "token", "client", {"quality_remote": "original"}, "H")
        p.get = Mock(return_value={"Metadata": [self.data]})
        p.timeline, p.scrobble = Mock(), Mock()
        self.make(provider=p)
        self.item = p._item(self.data)

    def test_plays_both_parts_and_reports_one_title(self):
        m = self.start()
        m.prop("time-pos", 59)
        m.prop("eof-reached", True)
        m.fire("end-file", reason="eof")
        self.c.tick()
        self.p.scrobble.assert_not_called()
        self.assertEqual([c[1] for c in m.cmds if c[0] == "loadfile"],
                         ["https://home/first", "https://home/second"])
        m.fire("file-loaded")
        m.prop("duration", 60)
        m.prop("time-pos", 10)
        self.c.tick()
        self.assertEqual((self.c.time_s, self.c.duration_s), (70, 120))
        m.prop("time-pos", 59)
        m.fire("end-file", reason="eof")
        self.c.tick()
        self.assertTrue(self.c.pop_result()["watched"])
        self.assertEqual(self.p.timeline.call_args.args[1:4], ("stopped", 120000, 120000))
        self.p.scrobble.assert_called_once()

    def test_resume_and_seek_use_part_time(self):
        self.data["viewOffset"] = 90000
        m = self.start()
        self.assertIn(["loadfile", "https://home/second", "replace"], m.cmds)
        self.assertEqual(m.props["start"], "30.0")
        self.assertEqual(self.c.resume_time_s, 90)
        self.c._seek(self.c.s, m, 75, absolute=True)
        self.assertIn(["seek", "15.0", "absolute"], m.cmds)
        self.c._seek(self.c.s, m, 45, absolute=True)
        self.assertIn(["loadfile", "https://home/first", "replace"], m.cmds)
        self.assertEqual(m.props["start"], "45.0")

    def test_dropped_first_part_only_saves_confirmed_time(self):
        m = self.start()
        m.fire("end-file", reason="eof")
        self.c.tick()
        self.p.scrobble.assert_not_called()
        self.assertEqual(self.p.timeline.call_args.args[1:4], ("stopped", 20000, 120000))

    def test_incomplete_metadata_and_conversion_are_rejected(self):
        with self.assertRaises(plex.TranscodeRefused):
            self.p.play_info(self.item, opts={"mode": "transcode"})
        del self.parts[1]["duration"]
        with self.assertRaises(plex.PlexError):
            self.p.play_info(self.item)
