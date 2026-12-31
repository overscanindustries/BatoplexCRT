"""Settings upgrades and full screen previews with music playing."""
import os
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import Mock

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame  # noqa: E402

from batoplex import config, saveropts  # noqa: E402
from batoplex.app import App  # noqa: E402
from test_config import read, settings_with  # noqa: E402


class TestSaverUpgrade(unittest.TestCase):
    def test_install_and_upgrade_survive_save(self):
        with tempfile.TemporaryDirectory() as data:
            path = os.path.join(data, "settings.json")
            st = config.Settings(path)
            self.assertEqual(st["screensaver_type"], "aquarium")
            self.assertTrue(st.save())
            self.assertEqual(config.Settings(path)["screensaver_type"], "aquarium")
        for old in ({}, {"screensaver_min": 0}, {"screensaver_type": "rain"}):
            st, path = settings_with(old)
            want = old.get("screensaver_type", "aquarium")
            self.assertEqual(st["screensaver_type"], want)
            self.assertTrue(st.save())
            self.assertEqual(config.Settings(path)["screensaver_type"], want)
            st["screensaver_type"] = "aquarium"
            self.assertTrue(st.save())
            self.assertEqual(config.Settings(path)["screensaver_type"], "aquarium")

    def test_retired_savers_and_shuffle(self):
        for kind in ("polygons", "tunnel", "flying", "fire", "city", "maze", "art"):
            for pool, want in (([kind, "rain"], ["rain"]), ([kind], ["aquarium"])):
                st, path = settings_with({"screensaver_type": kind, "saver_opts": {
                    kind: {"objects": "mixed"},
                    "bounce": {"art": "posters"},
                    "shuffle": {"set": pool, "every": 30}}})
                self.assertTrue(st.save())
                st = config.Settings(path)
                self.assertEqual(st["screensaver_type"], "aquarium")
                self.assertNotIn(kind, st["saver_opts"])
                self.assertEqual(saveropts.get(st, "bounce", "art"), "posters")
                self.assertEqual(saveropts.shuffle_set(st), want)
                self.assertEqual(saveropts.get(st, "shuffle", "every"), 30)

    def test_wide_tanks_keep_lighting_and_feeding(self):
        kept = {"moon": "always", "feed": "rare", "bursts": False}
        for tank in ("mixed", "reef", "fresh"):
            st, path = settings_with({"screensaver_type": "aquarium", "saver_opts": {
                "aquarium": dict(kept, music="keep", tank=tank, activity="calm", fish="many",
                                 pan="slow", frogs=1, sp_reef=["clown"])}})
            self.assertTrue(st.save())
            st = config.Settings(path)
            self.assertEqual(st["saver_opts"]["aquarium"], kept)
            self.assertNotIn("music", st["saver_opts"]["aquarium"])
            self.assertEqual(saveropts.get(st, "aquarium", "style"), "classic")

    def test_old_music_options_are_removed_without_losing_other_choices(self):
        st, path = settings_with({"screensaver_music": "keep", "screensaver_type": "bounce",
                                  "saver_opts": {"bounce": {"music": "album", "art": "posters"},
                                                 "shuffle": {"music": "keep"}}})
        self.assertTrue(st.save())
        self.assertNotIn("screensaver_music", read(path))
        self.assertEqual(read(path)["saver_opts"], {"bounce": {"art": "posters"}})

    def music_app(self, visualizer=None):
        from batoplex.screens import Screen

        pygame.init()
        app = App.__new__(App)
        app.settings, _ = settings_with({"screensaver_type": "rain"})
        app.src_gen, app.sources, app.secrets, app.saver = 1, None, {}, None
        app.music = SimpleNamespace(state="playing", active=True)
        app.visualizer = visualizer or SimpleNamespace(unavailable=False)
        if visualizer is None:
            app.open_visualizer = Mock()
        app._snapshot = Mock()
        app.playback = SimpleNamespace(session="idle")
        app.stack = [Screen(app)]
        app.args = SimpleNamespace()
        return app

    def test_music_uses_visualizer_for_every_type(self):
        app = self.music_app()
        for kind in saveropts.SAVERS:
            for state in ("playing", "loading"):
                with self.subTest(kind=kind, state=state):
                    app.settings["screensaver_type"] = kind
                    app.music.state = state
                    app.start_saver()
                    app.open_visualizer.assert_called_once_with(saver=True)
                    app.open_visualizer.reset_mock()
                    self.assertIsNone(app.saver)

    def test_preview_and_unavailable_visualizer_show_selected_type(self):
        app = self.music_app()
        app.start_saver("rain", preview=True)
        app._saver_tick()
        self.assertEqual(app.saver.type, "rain")
        app.drop_saver()
        app.visualizer.unavailable = True
        app.start_saver()
        self.assertEqual(app.saver.type, "rain")
        app.open_visualizer.assert_not_called()

    def test_music_resumes_while_saver_runs(self):
        app = self.music_app()
        app.music.state = "paused"
        app.start_saver()
        self.assertEqual(app.saver.type, "rain")
        app.open_visualizer.assert_not_called()
        app.music.state = "playing"
        app._saver_tick()
        app.open_visualizer.assert_called_once_with(saver=True)

    def test_external_window_close_wakes_underlying_saver(self):
        from test_visualizer import Rig

        rig = Rig(binary=False)
        app = self.music_app(rig.v)
        app.music.state = "paused"
        app.start_saver()
        app.music.state = "playing"
        app._saver_tick()
        self.assertTrue(app.top.saver_mode)
        app._saver_tick()
        rig.main.returncode = 0  # The window closes without an input event.
        app.visualizer.tick()
        app.top.update()
        app._saver_tick()
        self.assertEqual(len(app.stack), 1)
        self.assertIsNone(app.saver)
        self.assertFalse(app.visualizer.active)
        self.assertEqual(app.music.state, "playing")

    def test_visualizer_startup_failure_restores_selected_saver_immediately(self):
        from test_visualizer import Rig

        rig = Rig(binary=False)
        app = self.music_app(rig.v)
        app.start_saver()
        self.assertTrue(app.top.saver_mode)
        rig.main.returncode = 1
        app.visualizer.tick()
        app.top.update()
        app._saver_tick()
        self.assertEqual(len(app.stack), 1)
        self.assertEqual(app.saver.type, "rain")
        self.assertEqual(app.music.state, "playing")

    def test_wake_closes_visualizer_without_stopping_music(self):
        app = self.music_app()
        app.music.stop = Mock(side_effect=lambda: setattr(app.music, "active", False))
        app.music.state, app.music.active = "idle", False
        app.start_saver("weather")
        app.music.state, app.music.active = "playing", True
        app._saver_tick()
        app.open_visualizer.assert_called_once_with(saver=True)
        app.stack.append(SimpleNamespace(saver_mode=True, no_saver=True, close=Mock()))
        app._saver_tick()
        app.music.stop.assert_not_called()
        queue = [("playpause", False)]
        app.inputs = SimpleNamespace(take_activity=lambda: True, queue=queue, flush=queue.clear)
        app._idle_tick()
        app.top.close.assert_called_once()
        app.music.stop.assert_not_called()
        self.assertIsNone(app.saver)
        self.assertEqual(queue, [("playpause", False)])

    def test_custom_tank_survives_until_style_change_or_confirmed_reset(self):
        from batoplex import inputs
        from batoplex.screens.saverset import CustomizeScreen
        tank = {"sp_classic": ["tetra"], "shrimp": False, "activity": "calm",
                "bursts": False, "moon": "always", "feed": "rare"}
        st, path = settings_with({"screensaver_min": 0, "screensaver_type": "aquarium",
                                  "saver_opts": {"aquarium": tank, "rain": {"size": "large"}}})
        stack = []
        app = SimpleNamespace(settings=st, saved=lambda ok: self.assertTrue(ok),
                              overlay=stack.append, pop=stack.pop)
        page = CustomizeScreen(app, "aquarium")
        self.assertEqual(page.rows()[0][3], "Custom")
        page.focus = 2
        page.handle(inputs.RIGHT)
        tank["feed"] = "normal"
        saved = config.Settings(path)
        self.assertEqual(saveropts.aquarium_style(saved), "custom")
        actual = saveropts.all_of(saved, "aquarium")
        for key, value in tank.items():
            self.assertEqual(actual[key], value)
        page.focus = 0
        page.handle(inputs.RIGHT)
        self.assertNotEqual(page.rows()[0][3], "Custom")
        self.assertNotIn("sp_classic", st["saver_opts"]["aquarium"])
        self.assertFalse(saveropts.all_of(st, "aquarium")["bursts"])
        page.focus = len(page.rows()) - 1
        page.handle(inputs.OK)
        stack[-1].handle(inputs.OK)  # Cancel has initial focus.
        self.assertEqual(saveropts.get(st, "aquarium", "moon"), "always")
        page.handle(inputs.OK)
        stack[-1].handle(inputs.LEFT)
        stack[-1].handle(inputs.OK)
        saved = config.Settings(path)
        self.assertEqual(saved["screensaver_min"], 0)
        self.assertEqual(saved["saver_opts"], {"rain": {"size": "large"}})

    def test_weather_place_survives_playlist_removal(self):
        from batoplex import inputs
        from batoplex.screens.saverset import CustomizeScreen
        st, path = settings_with({"screensaver_type": "weather",
                                  "saver_opts": {"weather": {"playlist": {"id": "1"}}}})
        stack = []
        app = SimpleNamespace(settings=st, saved=lambda ok: self.assertTrue(ok),
                              stack=stack, push=stack.append, pop=stack.pop)
        page = CustomizeScreen(app, "weather")
        stack.append(page)
        page.handle(inputs.RIGHT)
        self.assertEqual(page.rows()[0][3], "ZIP or City")
        page.focus = 1
        page.handle(inputs.OK)
        prompt = stack.pop()
        page.run_bg = lambda work, done, fail: done([{"name": "Chicago"}])
        prompt.on_done("Chicago")
        from batoplex import draw
        self.assertEqual(page.rows()[1][3], draw.with_chevron("Chicago"))
        self.assertNotIn("playlist", [row[1] for row in page.rows()])
        saved = config.Settings(path)["saver_opts"]["weather"]
        self.assertEqual(saved["where"]["name"], "Chicago")
        self.assertNotIn("playlist", saved)

    def test_type_picker_cancel_accept_and_off_timer(self):
        from batoplex import inputs
        from batoplex.screens.saverset import SaverScreen
        st, path = settings_with({"screensaver_type": "aquarium", "screensaver_min": 0})
        stack = []
        app = SimpleNamespace(settings=st, saved=lambda ok: self.assertTrue(ok),
                              stack=stack, push=stack.append, pop=stack.pop)
        page = SaverScreen(app)
        stack.append(page)
        self.assertEqual(page.rows()[2][3], "Off")
        for action, expected in ((inputs.BACK, "aquarium"), (inputs.OK, "bounce")):
            page.handle(inputs.OK)
            stack[-1].handle(inputs.DOWN)
            self.assertEqual(st["screensaver_type"], "aquarium")
            stack[-1].handle(action)
            self.assertIs(stack[-1], page)
            self.assertEqual(page.focus, 0)
            self.assertEqual(config.Settings(path)["screensaver_type"], expected)
            self.assertEqual(st["screensaver_min"], 0)

    def test_controls_match_the_selected_saver(self):
        from batoplex.screens.saverset import SaverScreen, CustomizeScreen
        st, _ = settings_with({})
        app = SimpleNamespace(settings=st)
        page = SaverScreen(app)
        custom = {"bounce", "rain", "aquarium", "weather", "shuffle"}
        for kind in saveropts.SAVERS:
            st["screensaver_type"] = kind
            rows = page.rows()
            keys = [r[1] for r in rows]
            expected = ["type", "customize"] if kind in custom else ["type"]
            self.assertEqual(keys, expected + ["min", "preview"])
            self.assertEqual(rows[-1][2], "Preview Full Screen")
            if kind in custom:
                rows += CustomizeScreen(app, kind).rows()
            for row in rows:
                self.assertTrue(saveropts.help_for(kind, row[1]), (kind, row))

    def test_shuffle_cannot_remove_last_selection(self):
        from batoplex import inputs
        from batoplex.screens.saverset import shuffle_set_screen
        st, path = settings_with({"saver_opts": {"shuffle": {"set": ["stars"]}}})
        app = SimpleNamespace(settings=st, saved=lambda ok: self.assertTrue(ok))
        screen = shuffle_set_screen(app)
        screen.focus = screen.keys.index("stars")
        screen.handle(inputs.OK)
        self.assertEqual(saveropts.shuffle_set(config.Settings(path)), ["stars"])
