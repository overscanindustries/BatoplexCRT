"""Sign-in, settings, screen calibration, exit confirmation, playback overlay."""
import threading
import time

import pygame

from .. import aspect, boot, draw, fonts, inputs, log, plex, tokens
from ..tokens import C
from . import Overlay, Screen, listlayout

L = log.get("screen")


class SignOutErrorScreen(Screen):
    """Keep the previous library closed until the device can remove its saved login."""
    no_saver = True
    name = "SIGN OUT"

    def handle(self, a):
        if a == inputs.OK:
            self.app.sign_out()
        elif a == inputs.BACK:
            self.app.confirm_exit()

    def draw(self, s):
        sf = self.safe
        x, y = sf["left"], sf["top"]
        w = 640 - sf["right"] - x
        draw.background(s)
        self.topbar(s, "Batoplex")
        draw.text(s, "Sign-out failed", "title", C["text"], x, y + 44, w=w)
        draw.error_line(s, "Your sign-in may still be on this device.", x, y + 104, w, style="body")
        draw.text(s, "Check device storage and try again.", "body", C["text2"], x, y + 148, w=w)
        draw.text(s, "To revoke access, remove Batoplex at", "body", C["text2"], x, y + 208, w=w)
        draw.text(s, "plex.tv/devices", "heading", C["text"], x, y + 240, w=w)
        self.hintbar(s, [("A", "Retry"), ("B", "Exit")])


class SignInScreen(Screen):
    no_saver = True
    name = "SIGN IN"

    def __init__(self, app, token=None):
        super().__init__(app)
        self.code = None
        self.status = "Finding your server…" if token else "Getting a code…"
        self.error = None
        self.stop = token is not None
        self.token = token           # set once plex.tv gives a token
        self.focus = 0
        if not self.stop:
            threading.Thread(target=self._flow, daemon=True).start()

    def _flow(self):
        cid = self.app.secrets.get("client_id")
        while not self.stop:
            try:
                pin = plex.PinLogin(cid)
                self.code = pin.start()
                self.status = "Waiting for you to enter the code…"
                self.error = None
                start = time.monotonic()
                while not self.stop and time.monotonic() - start < 600:
                    tok = pin.poll()
                    if tok:
                        self.stop = True
                        self.status = "Signed in. Finding your server…"
                        self.app.post(lambda t=tok: self.app.finish_signin(t, self))
                        return
                    time.sleep(2)
            except Exception as e:
                L.info("plex.tv sign-in failed: %s", e)    # the log only
                self.error = "Can't reach plex.tv. Retrying…"
                time.sleep(5)

    def handle(self, a):
        if a == inputs.OK and self.token:
            self.app.finish_signin(self.token, self)
        elif a == inputs.BACK:
            self.app.confirm_exit()

    def update(self):
        """The sign-in thread changes these fields without app.post."""
        sig = (self.code, self.status, self.error, self.token)
        d, self._sig = sig != getattr(self, "_sig", None), sig
        return d

    def draw(self, s):
        sf = self.safe
        draw.background(s)
        x = sf["left"]
        w = 640 - sf["right"] - x
        self.topbar(s, "Batoplex")
        if self.token:
            draw.text(s, "Connecting to Plex", "title", C["text"], x, sf["top"] + 44)
            if self.error:
                draw.error_line(s, self.error, x, sf["top"] + 104, w, style="body")
            else:
                draw.text(s, self.status, "body", C["text2"], x, sf["top"] + 104, w=w)
            self.hintbar(s, [("A", "Retry"), ("B", "Exit")])
            return
        draw.text(s, "Sign in to Plex", "title", C["text"], x, sf["top"] + 44)
        draw.text(s, "On a phone or computer, go to", "body", C["text2"], x, sf["top"] + 100)
        draw.text(s, "plex.tv/link", "title", C["text"], x, sf["top"] + 128)
        draw.text(s, "and enter this code:", "body", C["text2"], x, sf["top"] + 176)
        code = self.code or "••••"
        draw.rect(s, C["raised"], (x, sf["top"] + 212, 300, 112))
        draw.text(s, " ".join(code), "code", C["text"], x, sf["top"] + 218, w=300, align="center")
        if self.error:
            draw.error_line(s, self.error, x, sf["top"] + 336, w)
        else:
            draw.text(s, self.status, "small", C["text2"], x, sf["top"] + 336, w=w)
        self.hintbar(s, [("B", "Exit")])


def fit_lines(text, style, w, n):
    """text in at most n lines of width w, all of it shown. When it does not fit, the middle
    goes (an ellipsis): two long names that start the same still differ at their ends."""
    def fits(t):
        lines = draw.wrap(t, style, w, n)
        return (" ".join(lines).split() == t.split()
                and all(draw.width(ln, style) <= w for ln in lines)), lines
    ok, lines = fits(text)
    if ok:
        return lines
    for cut in range(1, len(text)):
        half = (len(text) - cut) // 2
        t = text[:half].rstrip() + "…" + text[len(text) - (len(text) - cut - half):].lstrip()
        ok, lines = fits(t)
        if ok:
            return lines
    return draw.wrap(text, style, w, n)


class ConfirmDialog(Overlay):
    """A question with two buttons, "{Verb}" then "Cancel". The focus starts
    on Cancel (focus=1); the exit dialog starts on Exit, as stock Plex does. The title wraps to
    three lines inside the box; the box grows and stays in the safe area."""
    name = "CONFIRM"
    W = tokens.DIALOG_W

    def __init__(self, app, under, title, yes_label, on_yes, no_label="Cancel", focus=1,
                 on_no=None):
        super().__init__(app, under)
        self.title = title
        self.labels, self.on_yes, self.on_no = (yes_label, no_label), on_yes, on_no
        self.focus = focus

    def handle(self, a):
        """The dialog closes first, then its callback runs. Cancel by button or by B both run
        on_no."""
        if a in (inputs.LEFT, inputs.RIGHT):
            self.focus = 1 - self.focus
        elif a == inputs.BACK:
            self.app.pop()
            if self.on_no:
                self.on_no()
        elif a == inputs.OK:
            self.app.pop()
            if self.focus == 0:
                self.on_yes()
            elif self.on_no:
                self.on_no()
        elif a == inputs.QUIT:
            self.app.quit()

    def geo(self):
        lines = fit_lines(self.title, "heading", self.W - 2 * tokens.DIALOG_PAD, 3)
        x, y, w, h = draw.dialog_geo(self.safe, len(lines))
        return x, y, w, h, lines

    def draw(self, s):
        self.draw_under(s)
        lines = self.geo()[4]
        draw.dialog_box(s, self.safe, lines, self.labels, self.focus)


class ExitDialog(ConfirmDialog):
    name = "EXIT"

    def __init__(self, app, under, on_no=None):
        super().__init__(app, under, "Exit Batoplex?", "Exit", app.quit, focus=0, on_no=on_no)


# Playback: Plex names and values (Plex TV apps, "Player" settings).
CHOICES = {
    "skip_intro": [("disabled", "Disabled"), ("manual", "Manually"), ("auto", "Automatically")],
    "skip_credits": [("disabled", "Disabled"), ("manual", "Manually"), ("auto", "Automatically")],
    "auto_play": [(False, "Off"), (True, "On")],
    "up_next": [("credits", "During Final Credits"), ("end", "When Video Finishes")],
    "autoplay_countdown_s": [(0, "Immediate"), (5, "5 Seconds"), (10, "10 Seconds"),
                             (15, "15 Seconds"), (30, "30 Seconds"), (60, "60 Seconds")],
    "passout_protection_h": [(0, "Never Prompt"), (1, "After 1 Hour"), (2, "After 2 Hours"),
                             (3, "After 3 Hours")],
    "rewind_on_resume_s": [(0, "None"), (5, "5 Seconds"), (10, "10 Seconds"), (15, "15 Seconds"),
                           (30, "30 Seconds")],
    "theme_music": [(False, "Off"), (True, "On")],
    "night_audio": [(False, "Off"), (True, "On")],
    "high_contrast": [(False, "Off"), (True, "On")],
    "menu_sounds": [(False, "Off"), (True, "On")],
    "auto_sign_in": [(False, "Off"), (True, "On")],
    "theme_volume": [(25, "Low"), (50, "Medium"), (75, "High")],
    "flicker_filter": [("normal", "Normal"), ("light", "Light"), ("off", "Off")],
    "aspect": aspect.MODES,
}


QUALITY_KEYS = ("quality_home", "quality_remote")   # Plex: Home Streaming, Remote Streaming


def choices(key):
    """The values of a setting: (value, label). Video Quality labels follow the screen (576p on
    a PAL screen), so they are made when asked."""
    return plex.quality_choices() if key in QUALITY_KEYS else CHOICES[key]


# The help line under the list for each row, by row key.
# A category row's key is "cat:" + its id. At most 52 characters on a page, 40 on the
# category list (the version text shares that line).
HELP = {
    "cat:playback": "Intros, credits and what plays next",
    "cat:video": "Quality, display mode and night audio",
    "cat:appearance": "Theme, contrast and menu sounds",
    "cat:saver": "Choose the screen saver and start time",
    "cat:tvsetup": "Fit and tune the picture on this TV",
    "cat:account": "Server, users, startup and sign out",
    "exit": "Close Batoplex",
    "theme_music": "Play a show's theme music while you browse it",
    "theme_volume": "How loud the theme music plays",
    "auto_sign_in": "Skip user selection and PIN entry at startup",
    "theme": "Change the colors and look of the menus",
    "high_contrast": "Higher contrast to make text easier to read",
    "menu_sounds": "Play sounds as you move through the menus",
    "skip_intro": "Show a Skip Intro button, or skip intros for you",
    "skip_credits": "Show a Skip Credits button, or skip credits for you",
    "auto_play": "Play the next episode when this one ends",
    "up_next": "Show Up Next during the credits or after the video",
    "autoplay_countdown_s": "How long Up Next waits before the next video plays",
    "passout_protection_h": "Pause and ask if you're still watching",
    "rewind_on_resume_s": "Jump back a little when you resume from pause",
    "quality_home": "Video quality from a server on your home network",
    "quality_remote": "Video quality from a server away from home",
    "aspect": "Default view for widescreen video",
    "night_audio": "Quiet sounds up, loud sounds down, clearer dialogue",
    "margins": "Adjust screen edges, subtitles and picture shape",
    "patterns": "Test images to check and adjust the TV's picture",
    "flicker_filter": "Soften fine lines so menus flicker less",
    "boot": "Launch Batoplex automatically when Batocera boots",
    "user": "Change who is watching",
    "signout": "Sign out of your Plex account on this device",
}

# The category list, in order: (id, title).
CATEGORIES = [("playback", "Playback"), ("video", "Video & Audio"),
              ("appearance", "Appearance"), ("saver", "Screen Saver"),
              ("tvsetup", "TV Setup"), ("account", "Account & System")]


def page_rows(app, cat, boot_ok=False, boot_on=False):
    """The rows of one Settings page: (kind, key, label, value). kind: choice | action | boot |
    text (only text: the focus skips it). A row shows only when it applies."""
    st = app.settings

    def ch(key, label):
        val = dict(choices(key)).get(st[key], str(st[key]))
        return ("choice", key, label, val)
    users = app.home_users_n() > 1
    out = []
    if cat == "playback":
        out += [ch("skip_intro", "Skip Intro"), ch("skip_credits", "Skip Credits"),
                ch("auto_play", "Auto Play")]
        if st["auto_play"]:
            out += [ch("up_next", "Show Up Next"),
                    ch("autoplay_countdown_s", "Auto Play Countdown Time"),
                    ch("passout_protection_h", "Passout Protection")]
        out.append(ch("rewind_on_resume_s", "Rewind on Resume"))
    elif cat == "appearance":
        from .. import theme
        out += [("action", "theme", "Theme", theme.cur.name), ch("high_contrast", "High Contrast")]
        if theme.cur.sounds:
            out.append(ch("menu_sounds", "Menu Sounds"))
        out.append(ch("theme_music", "Theme Music"))
        if st["theme_music"]:
            out.append(ch("theme_volume", "Theme Music Volume"))
    elif cat == "video":
        out += [ch("quality_home", "Home Streaming"), ch("quality_remote", "Remote Streaming")]
        out += [ch("aspect", "Display Mode"), ch("night_audio", "Night Audio")]
    elif cat == "tvsetup":
        out += [("action", "margins", "Screen Calibration", draw.CHEVRON),
                ch("flicker_filter", "Flicker Filter"),
                ("action", "patterns", "Test Patterns", draw.CHEVRON)]
    elif cat == "account":
        srv = app.secrets.get("server_name") or "None"
        out.append(("text", "server", "Server", srv))
        src = getattr(app, "sources", None)
        if src is not None and src.server_count() > 1:
            others = [src.server_name(k) for k in src.order if k != src.home_id]
            others = [n for n in others if n]
            if others:
                more = " +%d" % (len(others) - 1) if len(others) > 1 else ""
                out.append(("text", "servers", "Other Servers", others[0] + more))
        if users:
            prof = app.secrets.get("profile") or {}
            out.append(("action", "user", "Switch User", prof.get("title") or "Owner"))
            out.append(ch("auto_sign_in", "Automatically Sign In"))
        if boot_ok:
            out.append(("boot", "boot", "Start on Boot", "On" if boot_on else "Off"))
        out.append(("gap", "signout-gap", "", ""))
        out.append(("action", "signout", "Sign Out", ""))
    return out


class _SettingsList(Screen):
    """A Settings list with the help line of the focused row under it. The
    focus follows the row's key, so rows that come and go leave it on its row."""
    title = "Settings"

    def __init__(self, app):
        super().__init__(app)
        self.focus = 0
        self.focus_key = None
        self.top = 0

    def rows(self):
        return []

    def items(self):
        return listlayout.items(self.rows())

    def _resolve(self, items):
        if self.focus_key is not None:
            k = next((i for i, r in enumerate(items) if r[1] == self.focus_key), None)
            if k is not None:
                self.focus = k
        self.focus = max(0, min(self.focus, len(items) - 1))
        return items[self.focus] if items else None

    def close(self):
        """B: save and go back one level."""
        self.app.saved(self.app.settings.save())
        self.app.pop()

    def handle(self, a):
        items = self.items()
        r = self._resolve(items)
        if a == inputs.BACK:                     # Menu is not Back
            self.close()
        elif a in (inputs.UP, inputs.DOWN) and items:
            self.focus = max(0, min(len(items) - 1, self.focus + (1 if a == inputs.DOWN else -1)))
            self.focus_key = items[self.focus][1]
            _x, _w, y0, _y1 = listlayout.area(self)
            # The list and the help line under it change.
            self._press = pygame.Rect(0, y0 - 4, 641, 480 - self.safe["bottom"] - y0 + 4)
        elif a in (inputs.OK, inputs.LEFT, inputs.RIGHT) and r is not None:
            self.press(a, r[0], r[1])

    def press(self, a, kind, key):
        pass

    def update(self):
        return False                  # input and worker results redraw in the app

    def help_w(self):
        sf = self.safe
        return 640 - sf["left"] - sf["right"]

    def draw(self, s):
        draw.background(s)
        self.topbar(s, self.title)
        rows = self.rows()
        r = self._resolve(listlayout.items(rows))
        listlayout.draw_list(self, s, rows, self.focus)
        if r is not None and not getattr(self, "hide_hints", False):   # not under a dialog
            sf = self.safe
            draw.text(s, HELP.get(r[1], ""), "small", C["text2"], sf["left"],
                      480 - sf["bottom"] - 24, w=self.help_w())


class SettingsScreen(_SettingsList):
    """Settings: the category list. A category opens its page; the version
    shows in the bottom right corner here only."""
    name = "SETTINGS"

    def __init__(self, app):
        super().__init__(app)
        self.boot_ok = boot.available()           # Batocera with the Ports launcher only

    def rows(self):
        out = [("cat", "cat:" + c, title, "") for c, title in CATEGORIES]
        return out + [("action", "exit", "Exit Batoplex", "")]

    def close(self):
        self.app.saved(self.app.settings.save())
        self.app.back()                           # opened from the side panel: back to it

    def press(self, a, kind, key):
        if a != inputs.OK:
            return
        if kind == "cat":
            c = key[len("cat:"):]
            if c == "saver":
                from .saverset import SaverScreen
                self.app.push(SaverScreen(self.app))
            else:
                self.app.push(SettingsPage(self.app, c, dict(CATEGORIES)[c], self.boot_ok))
        elif key == "exit":
            self.app.saved(self.app.settings.save())
            self.app.confirm_exit()

    def version(self):
        return "Batoplex %s" % self.app.version

    def help_w(self):
        return super().help_w() - draw.width(self.version(), "small") - 16

    def draw(self, s):
        super().draw(s)
        sf = self.safe
        draw.text(s, self.version(), "small", C["dim"], 640 - sf["right"],
                  480 - sf["bottom"] - 24, align="right")


class SettingsPage(_SettingsList):
    """One Settings category: its rows, the category name in the top bar.
    Values change in the row: Left/Right step (clamped), A steps and wraps; each change
    saves."""
    name = "SETTINGS_PAGE"

    def __init__(self, app, cat, title, boot_ok=False):
        super().__init__(app)
        self.cat, self.title = cat, title
        self.boot_ok = boot_ok
        self.boot_on = boot_ok and boot.enabled()

    def rows(self):
        return page_rows(self.app, self.cat, self.boot_ok, self.boot_on)

    def press(self, a, kind, key):
        st = self.app.settings
        if kind == "choice":
            opts = [v for v, _ in choices(key)]
            if st[key] in opts:
                i = opts.index(st[key])
            elif isinstance(st[key], (int, float)) and not isinstance(st[key], bool):
                i = min(range(len(opts)), key=lambda k: abs(opts[k] - st[key]))   # old value
            else:
                i = 0
            if a == inputs.LEFT:
                i = max(0, i - 1)
            elif a == inputs.RIGHT:
                i = min(len(opts) - 1, i + 1)
            else:
                i = (i + 1) % len(opts)            # A steps through and wraps
            st[key] = opts[i]
            self.app.saved(st.save())
            if key == "high_contrast":
                self.app.apply_theme()
        elif kind == "boot":
            on = {inputs.LEFT: False, inputs.RIGHT: True}.get(a, not self.boot_on)
            def apply_boot():
                if self.app.saved(boot.set_enabled(on)):
                    self.boot_on = on
                    L.info("start on boot: %s", "on" if on else "off")

            if on != self.boot_on:
                if on and boot.replaces_game():
                    self.app.push(ConfirmDialog(
                        self.app, self, "Replace Batocera's startup game with Batoplex?",
                        "Replace", apply_boot))
                else:
                    apply_boot()
        elif a != inputs.OK or kind != "action":
            return
        elif key == "theme":
            from .themes import ThemeScreen
            self.app.push(ThemeScreen(self.app))
        elif key == "margins":
            self.app.push(CalibrateScreen(self.app))
        elif key == "patterns":
            from .patterns import PatternsScreen
            self.app.push(PatternsScreen(self.app))
        elif key == "user":
            self.app.saved(st.save())
            self.app.open_profiles()
        elif key == "signout":
            # The question lives at this row only; app.sign_out() also runs
            # when the token is refused (no question there).
            self.app.overlay(ConfirmDialog(self.app, self, "Sign out of Plex?", "Sign Out",
                                           self.app.sign_out))


class CalibrateScreen(Screen):
    """Measure the visible picture independently of the menu safe area."""
    no_saver = True
    name = "CALIBRATION"
    menu_title = "SCREEN CALIBRATION"
    menu_app_rows = False
    STEPS = ("Top-left corner", "Bottom-right corner", "Subtitle position", "Pixel shape")

    def __init__(self, app):
        super().__init__(app)
        self.step = 0

    def menu_items(self):
        return [("Reset", self.reset)]

    def reset(self):
        self.app.settings["calibration"] = dict(aspect.CALIBRATION)

    def handle(self, a):
        st = self.app.settings
        if a in (inputs.OK, inputs.RB, inputs.LB):
            self.step = (self.step + (-1 if a == inputs.LB else 1)) % len(self.STEPS)
        elif a == inputs.BACK:
            self.app.saved(st.save())
            self.app.pop()
        elif a == inputs.X:
            self.reset()
        elif a in (inputs.UP, inputs.DOWN, inputs.LEFT, inputs.RIGHT):
            cal = dict(st["calibration"])
            dx = int(a == inputs.RIGHT) - int(a == inputs.LEFT)
            dy = int(a == inputs.DOWN) - int(a == inputs.UP)
            if self.step < 2:
                x, y, sign = ("left", "top", 1) if self.step == 0 else ("right", "bottom", -1)
                for edge, delta in ((x, dx), (y, dy)):
                    cal[edge] += sign * delta * tokens.CAL_STEP
            elif self.step == 2 and dy:
                value = aspect.subtitle_bottom(st) - dy * tokens.CAL_STEP
                cal["subtitle"] = max(cal["bottom"] + tokens.CAL_SUB_GAP, value)
            elif self.step == 3:
                cal["square"] += dx * 2
            st["calibration"] = cal

    def update(self):
        return False

    def draw(self, s):
        st = self.app.settings
        cal = st["calibration"]
        s.fill(C["bg"])
        l, t, w, h = aspect.video_rect(cal)
        r, b = l + w, t + h
        draw.frame(s, C["track"], (l + 2, t + 2, w - 4, h - 4), 2)
        sf = self.safe
        x, y = sf["left"] + 16, sf["top"] + 20
        width = tokens.CANVAS_W - sf["right"] - x - 16
        bottom = tokens.CANVAS_H - sf["bottom"]
        draw.text(s, self.STEPS[self.step], "title", C["text"], x, y)
        draw.text(s, f"{self.step + 1} / {len(self.STEPS)}", "label", C["text2"], x + width, y + 4,
                  align="right")
        hints_y = bottom - 48
        if self.step < 2:
            n = tokens.CAL_BRACKET
            for i, (cx, cy, vx, vy) in enumerate(((l, t, l, t), (r - n, b - 4, r - 4, b - n))):
                color = C["focus"] if i == self.step else C["dim"]
                draw.rect(s, color, (cx, cy, n, 4))
                draw.rect(s, color, (vx, vy, 4, n))
            prompt = "Move the bright corner until you can see both lines."
            value = ("Left  %d px      Top  %d px" % (cal["left"], cal["top"]) if not self.step
                     else "Right  %d px      Bottom  %d px" % (cal["right"], cal["bottom"]))
            draw.text(s, value, "label", C["text"], x, y + 124)
        elif self.step == 2:
            prompt = "Press Up or Down to move the subtitles."
            hints_y = y + 100
            size = round(tokens.SUB_SAMPLE_SIZE * aspect.subtitle_scale(st))
            font = fonts.get("semi", size)
            sample = font.render("Sample subtitles", True, C["text"])
            sy = tokens.MODE_H - aspect.subtitle_bottom(st) - sample.get_height()
            s.blit(sample, ((tokens.MODE_W - sample.get_width()) // 2, draw.even(sy)))
        else:
            prompt = "Press Left or Right until the circle looks round."
            sw, sh = cal["square"], tokens.CAL_SQUARE
            box = pygame.Rect(0, 0, sw, sh)
            box.center = (l + w // 2, draw.even((y + 76 + hints_y) // 2))
            draw.frame(s, C["text2"], box, 2)
            pygame.draw.ellipse(s, C["focus"], box, 4)
        draw.paragraph(s, prompt, "body", C["text2"], x, y + 44, width, 2)
        if not getattr(self, "hide_hints", False):
            draw.hints(s, [("dpad", "Adjust"), ("A", "Next"), ("menu", "Options"),
                           ("B", "Back")], x, hints_y, width)


class PlayingScreen(Screen):
    """Start card while mpv starts (B cancels), and the error card if playback fails."""
    name = "PLAYING"

    def __init__(self, app, item):
        super().__init__(app)
        self.item = item
        self.message = "Starting…"

    def update(self):
        """The playback session moves on its own (starting, error, the next item)."""
        pb = self.app.playback
        it = pb.s.item if pb.s is not None else self.item
        sig = (pb.session, pb.message, self.message, id(it))
        d, self._sig = sig != getattr(self, "_sig", None), sig
        return d

    def draw(self, s):
        s.fill((0, 0, 0))
        sf = self.safe
        pb = self.app.playback
        err = pb.session == "error"
        it = pb.s.item if pb.s is not None else self.item     # a playlist can move on
        w = 640 - sf["right"] - sf["left"]
        draw.text(s, it.hero_title, "heading", C["text"], sf["left"], 200, w=w)
        if err:      # the cause is in the log (playback error: ...), not on screen (2.8)
            draw.error_line(s, pb.message or "Can't play this video", sf["left"], 236, w,
                            style="body")
        else:
            draw.text(s, self.message, "body", C["text2"], sf["left"], 236, w=w)
        if err:
            self.hintbar(s, [("A", "OK")])
        elif pb.session == "starting":
            self.hintbar(s, [("B", "Cancel")])
