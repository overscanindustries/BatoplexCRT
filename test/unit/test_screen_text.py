"""On the migrated screens, text is 18 px or more (tag caps 16) and stays
inside the safe area at the smallest and largest margins."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(__file__))
os.environ.setdefault("BATOPLEX_HOME", tempfile.mkdtemp())
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame  # noqa: E402

from batoplex import draw, fonts, tokens  # noqa: E402
from batoplex.screens import Screen  # noqa: E402
from batoplex.screens import nowplaying as npm, album as am  # noqa: E402
from test_now_playing import App as NPApp  # noqa: E402
from test_album_screen import App as AlbumApp, tracks  # noqa: E402

MARGINS = ({"left": 8, "right": 8, "top": 16, "bottom": 16},
           {"left": 72, "right": 72, "top": 72, "bottom": 72})


class TextRecorder:
    def __init__(self, target=None):
        self.rects, self.real, self.target = [], draw.text, target

    def __enter__(self):
        def rec(surf, s, style, color, x, y, w=None, align="left", alpha=None):
            used = self.real(surf, s, style, color, x, y, w=w, align=align, alpha=alpha)
            if self.target is not None and surf is not self.target:
                return used
            _f, line, _u = fonts.style(style)
            tx = x - used if align == "right" else (x + ((w or 0) - used) // 2
                                                     if align == "center" else x)
            if s:
                self.rects.append((style, s, pygame.Rect(int(tx), int(y), used, line)))
            return used
        draw.text = rec
        return self

    def __exit__(self, *a):
        draw.text = self.real


class TestScreenText(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()

    def check(self, scr, app):
        for safe in MARGINS:
            app.settings["safe"] = safe
            box = pygame.Rect(safe["left"], safe["top"], 640 - safe["left"] - safe["right"],
                              480 - safe["top"] - safe["bottom"])
            surf = pygame.Surface((641, 480))
            with TextRecorder(surf) as t:
                scr.draw(surf)
            self.assertTrue(t.rects)
            for style, s, r in t.rects:
                self.assertTrue(box.contains(r), (type(scr).__name__, s, r, safe))
                self.assertGreaterEqual(tokens.TYPE[style][1], 16 if style == "tag" else 18,
                                        (s, style))

    def test_now_playing_and_up_next(self):
        app = NPApp()
        s = npm.NowPlayingScreen(app)
        app.push(s)
        self.check(s, app)
        s.set_view("queue")
        self.check(s, app)

    def test_album(self):
        real = Screen.run_bg
        Screen.run_bg = lambda scr, fn, done, fail=None: done(fn())
        try:
            app = AlbumApp(tracks(14, discs=True))
            s = am.AlbumScreen(app, am.Item("a1", "album", "A Long Album Title That Wraps",
                                            artist="Band", year=1984, server_id="S"),
                               library="Music")
            app.push(s)
            s.handle("right")
            self.check(s, app)
        finally:
            Screen.run_bg = real

    def test_settings_themes_savers_radio_and_auth_safe_area(self):
        import types
        from unittest import mock
        from batoplex import config, boot
        from batoplex.screens import system, themes, saverset, radio, profile
        st = config.Settings(os.path.join(tempfile.mkdtemp(), "s.json"))
        app = types.SimpleNamespace(
            settings=st, version=config.VERSION, secrets={"server_name": "Den", "profile": {"title": "Alex"}},
            sources=types.SimpleNamespace(server_count=lambda: 1, providers={}, home=None,
                                          all=lambda: []),
            music=types.SimpleNamespace(active=False, live=False, track=None, version=0),
            inputs=types.SimpleNamespace(pad=True),
            home_users_n=lambda: 2, src_gen=1, saver=None,
            stack=[], images=None, toasts=[],
            post=lambda fn: fn(),
        )
        with mock.patch.object(boot, "available", lambda: False):
            self.check(system.SettingsScreen(app), app)
            for cat, title in system.CATEGORIES:
                if cat != "saver":
                    self.check(system.SettingsPage(app, cat, title, False), app)
        self.check(themes.ThemeScreen(app), app)
        self.check(saverset.SaverScreen(app), app)
        self.check(saverset.TypeScreen(app), app)
        self.check(saverset.CustomizeScreen(app, "weather"), app)
        self.check(radio.RadioScreen(app), app)
        si = system.SignInScreen(app, token="tok")
        si.code, si.status = "ABCD", "Check your server connection"
        self.check(si, app)
        users = [{"id": "1", "title": "Alex", "protected": False, "thumb": None},
                 {"id": "2", "title": "Sam", "protected": True, "thumb": None}]
        ps = profile.ProfileScreen(app, at_launch=True)
        ps.users, ps.loading = users, False
        self.check(ps, app)
        self.check(profile.PinScreen(app, types.SimpleNamespace(busy=False), users[1]), app)

    def test_weather_custom_unset_never_calls_geoip_and_respects_safe_area(self):
        import random
        import types
        from unittest import mock
        from batoplex import config, weather as wmod
        from batoplex.savers import weather as wsaver
        st = config.Settings(os.path.join(tempfile.mkdtemp(), "s.json"))
        for safe in MARGINS:
            st["safe"] = safe
            area = pygame.Rect(safe["left"], safe["top"], 640 - safe["left"] - safe["right"],
                               480 - safe["top"] - safe["bottom"])
            host = types.SimpleNamespace(app=types.SimpleNamespace(settings=st), rng=random.Random(1),
                                         area=area, inset=False, setting="weather", alive=lambda: True)
            sv = wsaver.Saver(host, {"place": "custom", "units": "auto"})
            with mock.patch.object(wmod, "locate", side_effect=AssertionError("GeoIP leaked")):
                self.assertFalse(sv._want(100.0))
            surf = pygame.Surface((641, 480))
            sv.draw(surf)
            lx, ty, rx, by = sv._safe_bounds()
            self.assertGreaterEqual(lx, area.left)
            self.assertGreaterEqual(ty, area.top)
            self.assertLessEqual(rx, area.right)
            self.assertLessEqual(by, area.bottom)
