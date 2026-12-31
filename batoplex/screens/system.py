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
        self.hintbar(s, [("A", "Retry"), ("B", "Exit")], essential=True)


class SignInScreen(Screen):
    no_saver = True
    name = "SIGN IN"
    menu_title = "SIGN IN"
    menu_app_rows = False

    def __init__(self, app, token=None):
        super().__init__(app)
        self.code = None
        self.status = "Finding your server…" if token else "Getting a link code…"
        self.error = None
        self.stop = token is not None
        self.token = token           # set once plex.tv gives a token
        self.focus = 0
        if not self.stop:
            threading.Thread(target=self._flow, daemon=True).start()

    def menu_items(self):
        if self.token:
            return [("Sign Out", self.app.sign_out)]
        return []

    def _flow(self):
        cid = self.app.secrets.get("client_id")
        expired = False
        while not self.stop:
            try:
                pin = plex.PinLogin(cid)
                self.code = pin.start()
                self.status = ("Code expired • New code ready" if expired
                               else "Waiting for you to enter the code…")
                self.error = None
                expired = False
                start = time.monotonic()
                while not self.stop and time.monotonic() - start < 600:
                    tok = pin.poll()
                    if tok:
                        self.stop = True
                        self.status = "Signed in. Finding your server…"
                        self.app.post(lambda t=tok: self.app.finish_signin(t, self))
                        return
                    time.sleep(2)
                if not self.stop:
                    self.code = None
                    expired = True
            except Exception as e:
                L.info("plex.tv sign-in failed: %s", e)    # the log only
                self.code = None
                self.error = "Can't reach plex.tv • Retrying…"
                time.sleep(5)

    def handle(self, a):
        if a == inputs.OK and self.token:
            self.app.finish_signin(self.token, self)
        elif a == inputs.X and self.token:
            self.app.sign_out()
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
        T = sf["top"]
        hint_y = 480 - sf["bottom"] - 24
        self.topbar(s, "Batoplex")
        if self.token:
            draw.text(s, "Connecting to Plex", "title", C["text"], x, T + 44, w=w)
            if self.error:
                draw.error_line(s, self.error, x, T + 104, w, style="body")
                if "securely" in self.error.lower():
                    draw.paragraph(
                        s,
                        "Enable Secure Connections in Plex, or set allow_insecure_local in settings.json",
                        "small", C["text2"], x, T + 144, w, 3)
            else:
                draw.text(s, self.status, "body", C["text2"], x, T + 104, w=w)
            hints = ([("A", "Retry"), ("X", "Sign Out"), ("B", "Exit")] if self.is_pad
                     else [("A", "Retry"), ("menu", "Options"), ("B", "Exit")])
            self.hintbar(s, hints, essential=True)
            return
        compact = (hint_y - T) < 372
        draw.text(s, "Sign in to Plex", "title", C["text"], x, T + (32 if compact else 44), w=w)
        if compact:
            draw.text(s, "Go to plex.tv/link and enter:", "body", C["text2"], x, T + 76, w=w)
            box_y, box_h = T + 112, 100
        else:
            draw.text(s, "On a phone or computer, go to", "body", C["text2"], x, T + 100, w=w)
            draw.text(s, "plex.tv/link", "title", C["text"], x, T + 128, w=w)
            draw.text(s, "and enter this code:", "body", C["text2"], x, T + 176, w=w)
            box_y, box_h = T + 212, 112
        code = self.code or "————"
        draw.rounded(s, C["raised"], (x, box_y, 300, box_h))
        draw.text(s, " ".join(code), "code", C["text"], x, box_y + (box_h - 100) // 2, w=300,
                  align="center")
        st_y = min(box_y + box_h + 12, hint_y - 28)
        if self.error:
            draw.error_line(s, self.error, x, st_y, w)
        else:
            draw.text(s, self.status, "small", C["text2"], x, st_y, w=w)
        self.hintbar(s, [("B", "Exit")], essential=True)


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
        if a == inputs.LEFT:
            self.focus = 0
        elif a == inputs.RIGHT:
            self.focus = 1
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
    "four_three_only": [(False, "Off"), (True, "On")],
    "title_logos": [(False, "Off"), (True, "On")],
    "theme_music": [(False, "Off"), (True, "On")],
    "button_hints": [(False, "Off"), (True, "On")],
    "night_audio": [(False, "Off"), (True, "On")],
    "auto_sign_in": [(False, "Off"), (True, "On")],
    "theme_volume": [(25, "Low"), (50, "Medium"), (75, "High")],
    "flicker_filter": [("normal", "Normal"), ("light", "Light"), ("off", "Off")],
    "sub_scale": [(0.85, "Small"), (1.0, "Normal"), (1.25, "Large")],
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
    "cat:appearance": "Theme, button hints and show theme music",
    "cat:saver": "Choose the screen saver and start time",
    "cat:tvsetup": "Fit and tune the picture on this TV",
    "cat:account": "Server, users, startup and sign out",
    "exit": "Close Batoplex",
    "four_three_only": "Show only 4:3 movies and episodes when browsing",
    "title_logos": "Show movie and series logos when available",
    "theme_music": "Play a show's theme music while you browse it",
    "theme_volume": "How loud the theme music plays",
    "auto_sign_in": "Skip user selection and PIN entry at startup",
    "theme": "Change the colors and look of the menus",
    "button_hints": "Show optional button hints throughout the app",
    "skip_intro": "Show a Skip Intro button, or skip intros for you",
    "skip_credits": "Show a Skip Credits button, or skip credits for you",
    "auto_play": "Play the next episode when this one ends",
    "up_next": "Show Up Next during the credits or after the video",
    "autoplay_countdown_s": "How long Up Next waits before the next video plays",
    "passout_protection_h": "Pause and ask if you're still watching",
    "rewind_on_resume_s": "Step back after pausing 10s or more",
    "quality_home": "Video quality from a server on your home network",
    "quality_remote": "Video quality from a server away from home",
    "aspect": "Default view for widescreen video",
    "sub_scale": "Text size for video subtitles",
    "night_audio": "Balance quiet dialogue and loud video effects",
    "margins": "Adjust screen edges, subtitles and picture shape",
    "patterns": "Test images to check and adjust the TV's picture",
    "flicker_filter": "Soften fine lines so menus flicker less",
    "boot": "Launch Batoplex automatically when Batocera boots",
    "server": "Choose your Home server and check connections",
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
                    ch("autoplay_countdown_s", "Auto Play Countdown")]
        out.append(ch("passout_protection_h", "Passout Protection"))
        out.append(ch("rewind_on_resume_s", "Rewind on Resume"))
    elif cat == "appearance":
        from .. import theme
        out += [("action", "theme", "Theme", draw.with_chevron(theme.cur.name)),
                ch("button_hints", "Button Hints"), ch("title_logos", "Title Logos"),
                ch("four_three_only", "4:3 Only")]
        out.append(ch("theme_music", "Theme Music"))
        if st["theme_music"]:
            out.append(ch("theme_volume", "Theme Music Volume"))
    elif cat == "video":
        out += [ch("quality_home", "Home Streaming"), ch("quality_remote", "Remote Streaming")]
        out += [ch("aspect", "Display Mode"), ch("sub_scale", "Subtitle Size"),
                ch("night_audio", "Night Audio")]
    elif cat == "tvsetup":
        out += [("action", "margins", "Screen Calibration", draw.CHEVRON),
                ch("flicker_filter", "Flicker Filter"),
                ("action", "patterns", "Test Patterns", draw.CHEVRON)]
    elif cat == "account":
        srv = app.secrets.get("server_name") or "None"
        src = getattr(app, "sources", None)
        extra = ""
        if src is not None and src.server_count() > 1:
            extra = " +%d" % (src.server_count() - 1)
        out.append(("action", "server", "Server", draw.with_chevron(srv + extra)))
        prof = app.secrets.get("profile") or {}
        if users:
            out.append(("action", "user", "Switch User",
                        draw.with_chevron(prof.get("title") or "Owner")))
        if users or prof.get("protected"):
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
    has_help_line = True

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
        return [("cat", "cat:" + c, title, draw.CHEVRON) for c, title in CATEGORIES] + [
            ("action", "exit", "Exit Batoplex", "")]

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
            new_val = opts[i]
            prof = self.app.secrets.get("profile") or {}
            if key == "auto_sign_in" and new_val is True and not st[key] and prof.get("protected"):
                name = prof.get("title") or "this user"
                def apply_auto():
                    st[key] = True
                    self.app.saved(st.save())
                self.app.overlay(ConfirmDialog(
                    self.app, self, "Skip PIN for %s at startup?" % name, "Turn On", apply_auto))
                return
            changed = st[key] != new_val
            st[key] = new_val
            self.app.saved(st.save())
            if changed and key == "four_three_only":
                self.app.browse_filter_changed()
        elif kind == "boot":
            on = {inputs.LEFT: False, inputs.RIGHT: True}.get(a, not self.boot_on)
            def apply_boot():
                ok = boot.set_enabled(on)
                if ok:
                    self.boot_on = on
                    L.info("start on boot: %s", "on" if on else "off")
                else:
                    if hasattr(self.app, "toast"):
                        self.app.toast("Couldn't update Start on Boot")
                if hasattr(self.app, "saved"):
                    self.app.saved(ok)

            if on != self.boot_on:
                if on and boot.replaces_game():
                    old = boot.replaced_name()
                    msg = ("Replace %s at startup with Batoplex?" % old if old
                           else "Replace Batocera's startup game with Batoplex?")
                    self.app.overlay(ConfirmDialog(self.app, self, msg, "Replace", apply_boot))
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
        elif key == "server":
            self.app.push(ServersScreen(self.app))
        elif key == "user":
            self.app.saved(st.save())
            self.app.open_profiles()
        elif key == "signout":
            # The question lives at this row only; app.sign_out() also runs
            # when the token is refused (no question there).
            self.app.overlay(ConfirmDialog(self.app, self, "Sign out of Plex?", "Sign Out",
                                           self.app.sign_out))


class ServersScreen(Screen):
    """Account & System > Server: inspect connected/saved servers and pick Home server."""
    name = "SERVERS"

    def __init__(self, app):
        super().__init__(app)
        self.focus = 0
        self.top = 0

    def _rows(self):
        src = getattr(self.app, "sources", None)
        home_id = getattr(src, "home_id", None) or self.app.secrets.get("server_id")
        rows, seen = [], set()
        if src is not None:
            for sid in src.order:
                p = src.providers.get(sid)
                name = getattr(p, "server_name", "") or (
                    self.app.secrets.get("server_name") if sid == home_id else "") or "Server"
                owned = "Owned" if getattr(p, "owned", True) else "Shared"
                tag = "Home • %s" % owned if sid == home_id else "Online • %s" % owned
                rows.append(("srv", sid, name, tag))
                seen.add(sid)
        for sid, srv in sorted((self.app.secrets.v.get("servers") or {}).items(),
                               key=lambda kv: (kv[1] or {}).get("name") or ""):
            if sid in seen or sid == "legacy":
                continue
            name = (srv or {}).get("name") or "Server"
            tag = "Home • Server offline" if sid == home_id else "Server offline"
            rows.append(("srv", sid, name, tag))
        rows.append(("gap", "srv-gap", "", ""))
        rows.append(("reconnect", "reconnect", "Reconnect Servers", ""))
        return rows

    def focus_identity(self):
        rows = listlayout.items(self._rows())
        return rows[min(self.focus, len(rows) - 1)][:2]

    def handle(self, a):
        its = listlayout.items(self._rows())
        if a == inputs.BACK:
            self.app.pop()
            return
        if a == inputs.QUIT:
            self.app.quit()
            return
        if not its:
            return
        if a in (inputs.UP, inputs.DOWN):
            self.focus = max(0, min(len(its) - 1, self.focus + (1 if a == inputs.DOWN else -1)))
        elif a == inputs.OK:
            r = its[max(0, min(self.focus, len(its) - 1))]
            if r[0] == "reconnect":
                self.app.toast("Reconnecting servers…")
                self.app._connect_others(include_home=True)
            elif r[0] == "srv":
                sid = r[1]
                home_id = getattr(self.app.sources, "home_id", None)
                if sid == home_id:
                    self.app.toast("%s is already your Home server" % r[2])
                else:
                    self.app.set_home_server(sid)

    def draw(self, s):
        draw.background(s)
        self.topbar(s, "Servers")
        rows = self._rows()
        its = listlayout.items(rows)
        self.focus = max(0, min(self.focus, len(its) - 1)) if its else 0
        home_id = getattr(getattr(self.app, "sources", None), "home_id", None)
        listlayout.draw_list(self, s, rows, self.focus,
                             current=lambda r: r[0] == "srv" and r[1] == home_id)
        self.hintbar(s, [("A", "Set Home"), ("B", "Back")])


class CalibrateScreen(Screen):
    """Measure the visible picture independently of the menu safe area."""
    no_saver = True
    name = "CALIBRATION"
    menu_title = "SCREEN CALIBRATION"
    menu_app_rows = False
    STEPS = ("Top-left corner", "Bottom-right corner", "Subtitle position", "Pixel shape")
    SUB_SCALES = (0.85, 1.0, 1.25)

    def __init__(self, app):
        super().__init__(app)
        self.step = 0
        st = app.settings
        self._orig_cal = dict(st["calibration"])
        self._orig_sub = st["sub_scale"]

    def _modified(self):
        st = self.app.settings
        return dict(st["calibration"]) != self._orig_cal or st["sub_scale"] != self._orig_sub

    def menu_items(self):
        return [("Reset", self._confirm_reset)]

    def _confirm_reset(self):
        self.app.overlay(ConfirmDialog(
            self.app, self, "Reset all screen calibration?", "Reset", self.reset))

    def reset(self):
        self.app.settings["calibration"] = dict(aspect.CALIBRATION)
        self.app.settings["sub_scale"] = 1.0
        if hasattr(self.app, "toast"):
            self.app.toast("Calibration reset")

    def _finish(self):
        st = self.app.settings
        ok = self.app.saved(st.save()) if hasattr(self.app, "saved") else st.save()
        if ok and hasattr(self.app, "toast"):
            self.app.toast("Calibration saved")
        if hasattr(self.app, "pop"):
            self.app.pop()

    def _discard(self):
        st = self.app.settings
        st["calibration"] = dict(self._orig_cal)
        st["sub_scale"] = self._orig_sub
        self.app.pop()

    def handle(self, a):
        st = self.app.settings
        if a == inputs.OK:
            if self.step == len(self.STEPS) - 1:
                self._finish()
            else:
                self.step += 1
        elif a in (inputs.RB, inputs.LB):
            self.step = (self.step + (-1 if a == inputs.LB else 1)) % len(self.STEPS)
        elif a == inputs.BACK:
            if self._modified():
                self.app.overlay(ConfirmDialog(
                    self.app, self, "Discard calibration changes?", "Discard", self._discard))
            else:
                self.app.pop()
        elif a == inputs.X:
            self._confirm_reset()
        elif a in (inputs.UP, inputs.DOWN, inputs.LEFT, inputs.RIGHT):
            cal = dict(st["calibration"])
            dx = int(a == inputs.RIGHT) - int(a == inputs.LEFT)
            dy = int(a == inputs.DOWN) - int(a == inputs.UP)
            if self.step < 2:
                x, y, sign = ("left", "top", 1) if self.step == 0 else ("right", "bottom", -1)
                for edge, delta in ((x, dx), (y, dy)):
                    cal[edge] += sign * delta * tokens.CAL_STEP
            elif self.step == 2:
                if dy:
                    floor = cal["bottom"] + tokens.CAL_SUB_GAP
                    value = aspect.subtitle_bottom(st) - dy * tokens.CAL_STEP
                    cal["subtitle"] = max(floor, value)
                if dx:
                    cur = aspect.subtitle_scale(st)
                    idx = min(range(len(self.SUB_SCALES)),
                              key=lambda k: abs(self.SUB_SCALES[k] - cur))
                    st["sub_scale"] = self.SUB_SCALES[max(0, min(len(self.SUB_SCALES) - 1, idx + dx))]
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
            prompt = ("Press Right and Down until both lines appear." if not self.step
                      else "Press Left and Up until both lines appear.")
            value = ("Left  %d px      Top  %d px" % (cal["left"], cal["top"]) if not self.step
                     else "Right  %d px      Bottom  %d px" % (cal["right"], cal["bottom"]))
            draw.text(s, value, "label", C["text"], x, y + 124)
        elif self.step == 2:
            prompt = "Up/Down moves height • Left/Right changes size."
            hints_y = y + 132
            scale = aspect.subtitle_scale(st)
            size_lbl = dict(CHOICES["sub_scale"]).get(
                min(self.SUB_SCALES, key=lambda v: abs(v - scale)), "Normal")
            h_lbl = "Auto" if not cal["subtitle"] else "%d px" % cal["subtitle"]
            draw.text(s, "Height: %s • Size: %s" % (h_lbl, size_lbl), "label", C["text"],
                      x, y + 96, w=width)
            size = round(tokens.SUB_SAMPLE_SIZE * scale)
            font = fonts.get("semi", size)
            lines = ("Sample subtitles", "Second line preview")
            lh = font.get_height() + 4
            sy = tokens.MODE_H - aspect.subtitle_bottom(st) - lh * len(lines)
            for idx, ln in enumerate(lines):
                outline = font.render(ln, True, (0, 0, 0))
                fg = font.render(ln, True, C["text"])
                sx = (tokens.MODE_W - fg.get_width()) // 2
                ly = draw.even(sy + idx * lh)
                for ox, oy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
                    s.blit(outline, (sx + ox, ly + oy))
                s.blit(fg, (sx, ly))
        else:
            prompt = "Press Left or Right until the circle looks round."
            ratio = cal["square"] / float(tokens.CAL_SQUARE)
            r_lbl = "Shape: %.2f%s" % (ratio, " (Default)" if cal["square"] == tokens.CAL_SQUARE else "")
            draw.text(s, r_lbl, "label", C["text"], x, y + 92, w=width)
            sw, sh = cal["square"], tokens.CAL_SQUARE
            box = pygame.Rect(0, 0, sw, sh)
            box.center = (l + w // 2, draw.even((y + 124 + hints_y) // 2))
            draw.frame(s, C["text2"], box, 2)
            pygame.draw.ellipse(s, C["focus"], box, 4)
        draw.paragraph(s, prompt, "body", C["text2"], x, y + 44, width, 2)
        ok_lbl = "Done" if self.step == len(self.STEPS) - 1 else "Next"
        self.hintbar(s, [("dpad", "Adjust"), ("A", ok_lbl), ("menu", "Options"),
                         ("B", "Back")], bounds=(x, hints_y, width), essential=True)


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
            msg = getattr(pb, "start_msg", None) or self.message
            draw.text(s, msg, "body", C["text2"], sf["left"], 236, w=w)
        if err:
            self.hintbar(s, [("A", "Retry"), ("B", "Back")])
        elif pb.session == "starting":
            self.hintbar(s, [("B", "Cancel")])
