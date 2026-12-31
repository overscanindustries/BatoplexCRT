"""Settings as a category list with pages: every old row on one page,
help copy for each focusable row, text rows the focus skips, and the side panel return."""
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(__file__))
os.environ.setdefault("BATOPLEX_HOME", tempfile.mkdtemp())
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame  # noqa: E402

from batoplex import boot, draw, inputs, theme  # noqa: E402
from batoplex.app import App as RealApp  # noqa: E402
from batoplex.screens import system  # noqa: E402
from test_bands import Bench, fake_app  # noqa: E402

# The keys of the old single Settings list (Exit stays on the list).
OLD_KEYS = {"skip_intro", "skip_credits", "auto_play", "up_next", "autoplay_countdown_s",
            "passout_protection_h", "rewind_on_resume_s", "night_audio", "theme_music",
            "theme_volume", "quality_home", "quality_remote", "theme", "button_hints",
            "title_logos", "four_three_only",
            "sub_scale", "margins", "patterns", "flicker_filter", "aspect", "saver", "boot",
            "server", "user", "auto_sign_in", "signout"}


class TwoServers:
    home_id, order = "A", ["A", "B"]

    def server_count(self):
        return 2

    def server_name(self, sid):
        return {"A": "Home", "B": "Friend"}[sid]


def full_app():
    """Every condition on: two Home users, two servers, Auto Play and Theme Music On."""
    app = fake_app()
    app.home_users_n = lambda: 2
    app.sources = TwoServers()
    app.settings["auto_play"] = True
    app.settings["theme_music"] = True
    return app


def all_rows(app):
    return {c: system.page_rows(app, c, boot_ok=True) for c, _t in system.CATEGORIES}


class TestPages(unittest.TestCase):
    def test_every_old_key_on_exactly_one_page(self):
        pages = all_rows(full_app())
        keys = [r[1] for rows in pages.values() for r in rows if r[0] != "gap"]
        self.assertEqual(sorted(keys), sorted(OLD_KEYS - {"saver"}))      # each once, none lost or added

    def test_every_focusable_row_has_help(self):
        for app in (full_app(),):
            with mock.patch.object(boot, "available", lambda: True):
                scr = system.SettingsScreen(app)
            rows = scr.rows() + [r for rows in all_rows(app).values() for r in rows]
            for r in rows:
                if draw.focusable(r):
                    self.assertIn(r[1], system.HELP, r)
                    limit = 40 if r[0] == "cat" or r[1] == "exit" else 52
                    self.assertLessEqual(len(system.HELP[r[1]]), limit, r)

    def test_account_rows_focusable(self):
        app = full_app()
        page = system.SettingsPage(app, "account", "Account")
        self.assertEqual([r[1] for r in page.items()], ["server", "user", "auto_sign_in", "signout"])
        for a in [inputs.UP] * 3 + [inputs.DOWN] * 4 + [inputs.UP] * 4:
            page.handle(a)
            self.assertIn(page.items()[page.focus][1], ("server", "user", "auto_sign_in", "signout"))

    def test_category_list_and_pages(self):
        app = full_app()
        app.pushed = []
        app.push = lambda scr, panel=None: app.pushed.append(scr)
        with mock.patch.object(boot, "available", lambda: False):
            scr = system.SettingsScreen(app)
        self.assertEqual([r[2] for r in scr.rows()],
                         ["Playback", "Video & Audio", "Appearance", "Screen Saver",
                          "TV Setup", "Account & System", "Exit Batoplex"])
        self.assertTrue(all(r[3] == draw.CHEVRON for r in scr.rows()[:-1]))
        self.assertEqual(scr.rows()[-1][3], "")
        pos, _top, total = draw.list_layout(scr.rows(), 0, 316, 0)
        self.assertEqual(len(pos), 7)
        self.assertLessEqual(total, 316)
        scr.handle(inputs.DOWN)
        scr.handle(inputs.OK)
        page = app.pushed[-1]
        self.assertEqual((page.cat, page.title), ("video", "Video & Audio"))

    def test_screen_saver_category_opens_saver_screen(self):
        from batoplex.screens.saverset import SaverScreen
        app = full_app()
        app.pushed = []
        app.push = lambda scr, panel=None: app.pushed.append(scr)
        with mock.patch.object(boot, "available", lambda: False):
            scr = system.SettingsScreen(app)
        for _ in range(3):
            scr.handle(inputs.DOWN)
        scr.handle(inputs.OK)
        self.assertIsInstance(app.pushed[-1], SaverScreen)

    def test_category_page_row_order(self):
        app = full_app()
        with mock.patch.object(boot, "available", lambda: True):
            playback = system.page_rows(app, "playback")
            tv = system.page_rows(app, "tvsetup")
            account = system.page_rows(app, "account", boot_ok=True)
        self.assertEqual([r[1] for r in playback],
                         ["skip_intro", "skip_credits", "auto_play", "up_next",
                          "autoplay_countdown_s", "passout_protection_h", "rewind_on_resume_s"])
        self.assertEqual([r[1] for r in tv], ["margins", "flicker_filter", "patterns"])
        self.assertEqual([r[1] for r in account],
                         ["server", "user", "auto_sign_in", "boot",
                          "signout-gap", "signout"])

    def test_conditional_controls(self):
        app = fake_app()
        app.settings["auto_play"] = False
        app.settings["theme_music"] = False

        def keys(cat):
            return [r[1] for r in system.page_rows(app, cat) if draw.focusable(r)]

        self.assertEqual(keys("playback"), ["skip_intro", "skip_credits", "auto_play",
                                            "passout_protection_h", "rewind_on_resume_s"])
        self.assertEqual(keys("appearance"),
                         ["theme", "button_hints", "title_logos", "four_three_only", "theme_music"])
        self.assertEqual(keys("account"), ["server", "signout"])

    def test_page_choice_and_back(self):
        app = full_app()
        app.saved = lambda ok: ok
        app.popped = 0
        app.pop = lambda: setattr(app, "popped", app.popped + 1)
        page = system.SettingsPage(app, "playback", "Playback")
        page.handle(inputs.DOWN)
        page.handle(inputs.DOWN)                      # Auto Play
        page.handle(inputs.OK)
        self.assertIs(app.settings["auto_play"], False)
        self.assertEqual(page.items()[page.focus][1], "auto_play")
        page.handle(inputs.MENU)                      # Menu is not Back
        self.assertEqual(app.popped, 0)
        page.handle(inputs.BACK)
        self.assertEqual(app.popped, 1)

    def test_button_hints_follow_the_active_profile(self):
        from batoplex.screens import Screen
        from batoplex.screens.panel import PanelScreen
        from batoplex.screens.search import SearchScreen
        pygame.font.init()
        app = fake_app()
        app.saved = self.assertTrue
        app.auth_lost = mock.Mock()
        page = system.SettingsPage(app, "appearance", "Appearance")
        panel = PanelScreen(app, Screen(app))
        search = SearchScreen(app)

        def check(enabled):
            for screen in (panel, search):
                with self.subTest(screen=screen.name, enabled=enabled), mock.patch.object(draw, "hints") as hints:
                    screen.draw(app.canvas)
                    self.assertEqual(hints.called, enabled)

        check(False)
        bottom = panel.geo()["settings_y"]
        page.handle(inputs.DOWN)
        page.handle(inputs.OK)
        check(True)
        self.assertLess(panel.geo()["settings_y"], bottom)
        app.settings.profile = "second"
        check(False)
        app.settings.profile = "default"
        check(True)
        page.handle(inputs.OK)
        check(False)

    def test_both_channel_guides_hide_optional_hints(self):
        from batoplex.screens.guide import GuideScreen, PictureGuide
        pygame.font.init()
        app = fake_app()
        app.lineup = mock.Mock(status={})
        app.lineup.visible.return_value = []
        app.lineup.pending.return_value = [mock.Mock(id="a", number=1)]
        app.lineup.pending.return_value[0].name = "Channel"
        app.lineup._tz.return_value = None
        guide = GuideScreen(app, "a")
        mini = PictureGuide(app, "a")
        for enabled in (False, True):
            app.settings["button_hints"] = enabled
            for render in (guide.draw, mini.draw_over):
                with mock.patch.object(draw, "hints") as hints:
                    render(app.canvas)
                    self.assertEqual(hints.called, enabled)

    def test_essential_instructions_and_confirmations_with_hints_off(self):
        pygame.font.init()
        app = fake_app()
        sign_in = system.SignInScreen(app, token="test")
        calibration = system.CalibrateScreen(app)
        with mock.patch.object(draw, "hints") as hints:
            sign_in.draw(app.canvas)
            hints.assert_called_once()
            hints.reset_mock()
            calibration.draw(app.canvas)
            hints.assert_called_once()
            hints.reset_mock()
            dialog = system.ConfirmDialog(app, calibration, "Reset?", "Reset", lambda: None)
            with mock.patch.object(draw, "dialog_box") as box:
                dialog.draw(app.canvas)
                self.assertEqual(box.call_args.args[3], ("Reset", "Cancel"))
                hints.assert_not_called()

    def test_sign_out_asks(self):
        app = full_app()
        app.stack = []
        app.overlay = lambda scr, kind="menu": app.stack.append(scr)
        app.pop = lambda result=None: app.stack.pop()
        app.sign_out = mock.Mock()
        page = system.SettingsPage(app, "account", "Account")
        page.handle(inputs.DOWN)                      # Switch User
        page.handle(inputs.DOWN)                      # Automatically Sign In
        page.handle(inputs.DOWN)                      # Sign Out
        page.handle(inputs.OK)
        dlg = app.stack[-1]
        self.assertEqual((dlg.title, dlg.labels, dlg.focus),
                         ("Sign out of Plex?", ("Sign Out", "Cancel"), 1))
        dlg.handle(inputs.OK)                         # Cancel
        app.sign_out.assert_not_called()
        page.handle(inputs.OK)
        app.stack[-1].handle(inputs.LEFT)
        app.stack[-1].handle(inputs.OK)
        app.sign_out.assert_called_once_with()

    def test_help_line_redraws_in_band(self):
        """Up/Down: the press band holds the list and the help line under it."""
        pygame.font.init()
        app = full_app()
        page = system.SettingsPage(app, "playback", "Playback")
        b = Bench(self, page, app)
        for a in ["down"] * 9 + ["up"] * 9:
            b.press(a, settle=1)

    def test_help_line_hides_under_a_dialog(self):
        pygame.font.init()
        app = full_app()
        page = system.SettingsPage(app, "video", "Video & Audio")
        drawn = []
        real = draw.text
        with mock.patch.object(draw, "text", lambda s, t, *a, **k: drawn.append(t) or
                               real(s, t, *a, **k)):
            page.draw(app.canvas)
            self.assertIn(system.HELP["quality_home"], drawn)
            drawn.clear()
            page.hide_hints = True
            page.draw(app.canvas)
            self.assertNotIn(system.HELP["quality_home"], drawn)


class Stack:
    """The navigation part of App: push, pop, overlay, back (the real ones)."""

    def __init__(self):
        self.stack, self.panels = [], []
        self.pre = None

    top = RealApp.top
    push = RealApp.push
    pop = RealApp.pop
    back = RealApp.back
    overlay = RealApp.overlay
    _snapshot = RealApp._snapshot

    def open_panel(self, focus=None):
        self.panels.append(focus)


class Page(system.Screen):
    def handle(self, a):
        if a == inputs.BACK:
            self.app.back()


class TestPanelReturn(unittest.TestCase):
    def test_b_reopens_panel_only_with_origin(self):
        app = Stack()
        root = Page(app)
        app.stack.append(root)
        p = Page(app)
        app.push(p, panel="radio")
        p.handle(inputs.BACK)
        self.assertEqual((app.stack, app.panels), ([root], ["radio"]))
        q = Page(app)
        app.push(q)                                   # opened some other way
        q.handle(inputs.BACK)
        self.assertEqual((app.stack, app.panels), ([root], ["radio"]))

    def test_other_pops_keep_the_panel_shut(self):
        app = Stack()
        app.stack.append(Page(app))
        app.push(Page(app), panel="playlists")
        app.pop()                                     # playback, a menu action, auto close
        self.assertEqual(app.panels, [])

    def test_exit_cancel_reopens_panel(self):
        from batoplex.screens.panel import PanelScreen
        app = Stack()
        app.stack.append(Page(app))
        app.quit = mock.Mock()
        panel = PanelScreen.__new__(PanelScreen)
        panel.app, panel.rows, panel.focus = app, [("home",), ("more",)], 1
        panel.column_w = lambda: 0
        app.overlay(panel, "panel")
        app.confirm_exit = lambda on_no=None: RealApp.confirm_exit(app, on_no)
        app.overlay = lambda scr, kind="menu": app.stack.append(scr)
        PanelScreen.handle(panel, inputs.BACK)
        dlg = app.stack[-1]
        self.assertIsInstance(dlg, system.ExitDialog)
        self.assertEqual(dlg.focus, 0)
        dlg.handle(inputs.BACK)
        self.assertEqual(app.panels, ["more"])
        app.quit.assert_not_called()



class TestCalibrateVideo(unittest.TestCase):
    def test_subtitles_stop_at_manual_lower_limit(self):
        app = fake_app()
        page = system.CalibrateScreen(app)
        page.handle(inputs.OK)
        page.handle(inputs.OK)
        for _ in range(15):
            before = system.aspect.subtitle_bottom(app.settings)
            page.handle(inputs.DOWN)
            self.assertLessEqual(system.aspect.subtitle_bottom(app.settings), before)
        self.assertEqual(app.settings["calibration"]["subtitle"], system.tokens.CAL_SUB_GAP)
        page.reset()
        self.assertEqual(app.settings["calibration"]["subtitle"], 0)

    def test_display_modes_match_playback_and_cycle_in_place(self):
        app = fake_app()
        app.saved = self.assertTrue
        page = system.SettingsPage(app, "video", "Video & Audio")
        self.assertEqual(system.choices("aspect"), system.aspect.MODES)
        self.assertEqual([label for _, label in system.choices("aspect")],
                         ["Full Picture", "Partial Zoom", "Zoom to Fill"])
        page.focus_key = "aspect"
        for expected in ("partial", "fill", "full"):
            page.handle(inputs.OK)
            self.assertEqual(app.settings["aspect"], expected)

    def test_four_steps_save_and_reset(self):
        app = fake_app()
        app.saved = self.assertTrue
        app.popped = 0
        app.pop = lambda: setattr(app, "popped", app.popped + 1)
        app.overlays = []
        app.overlay = lambda scr, kind="menu": app.overlays.append(scr)
        scr = system.CalibrateScreen(app)
        st = app.settings
        for action in (inputs.RIGHT, inputs.DOWN, inputs.OK, inputs.LEFT, inputs.UP,
                       inputs.RB, inputs.UP, inputs.RIGHT, inputs.OK, inputs.RIGHT, inputs.OK):
            scr.handle(action)
        self.assertEqual(app.popped, 1)
        self.assertEqual(st["calibration"], dict(left=4, top=4, right=4, bottom=4,
                                                 square=162, subtitle=48))
        self.assertEqual(st["sub_scale"], 1.25)
        self.assertEqual(type(st)(st.path)["calibration"], st["calibration"])
        self.assertEqual(st["safe"], system.tokens.SAFE)
        scr.handle(inputs.LB)
        self.assertEqual(scr.step, 2)
        scr.menu_items()[0][1]()                      # opens Reset confirmation dialog
        app.overlays[-1].on_yes()
        self.assertEqual(st["calibration"], system.aspect.CALIBRATION)
        self.assertEqual(st["sub_scale"], 1.0)

    def test_limits_and_safe_area(self):
        pygame.init()
        app = fake_app()
        app.saved = lambda ok: ok
        app.pop = lambda: None
        scr = system.CalibrateScreen(app)
        for step, actions in enumerate(((inputs.RIGHT, inputs.DOWN), (inputs.LEFT, inputs.UP),
                                        (inputs.DOWN,), (inputs.LEFT,))):
            for a in actions * 50:
                scr.handle(a)
            self.assertEqual(scr.step, step)
            scr.draw(app.canvas)
            scr.handle(inputs.OK)
        self.assertEqual(scr.step, 3)                 # Step 4 OK saves & finishes (no wrap)
        self.assertEqual(app.settings["safe"], dict.fromkeys(system.tokens.SAFE, 72))
        self.assertEqual(system.aspect.subtitle_bottom(app.settings), 80)

    def test_legacy_settings_reset_preserves_unrelated_preferences(self):
        import json
        st = fake_app().settings
        with open(st.path, "w") as f:
            json.dump(dict(safe={"left": 72}, aspect="14:9", video_margins=True,
                           night_audio=True), f)
        st = type(st)(st.path)
        self.assertEqual(st["safe"], system.tokens.SAFE)
        self.assertEqual(st["aspect"], "full")
        self.assertTrue(st["night_audio"])
        st["aspect"] = "partial"
        st.save()
        with open(st.path) as f:
            data = json.load(f)
        self.assertNotIn("video_margins", data)
        self.assertNotIn("safe", data)
        self.assertEqual(type(st)(st.path)["aspect"], "partial")


if __name__ == "__main__":
    unittest.main()
