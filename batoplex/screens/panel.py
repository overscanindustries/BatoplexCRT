"""Side panel with fixed navigation, playback shortcuts and the profile's ordered pins."""
import pygame

from .. import avatars, draw, inputs, tokens
from ..config import LIVE_PIN, SPECIAL_PINS, WATCH_PIN, RADIO_PIN, PLAYLIST_PIN
from ..tokens import C
from . import Overlay

W = tokens.PANEL_ROW_W  # row width
EDGE = tokens.PANEL_EDGE  # panel width from the safe left edge


class PanelScreen(Overlay):
    name = "PANEL"
    profile = None

    def __init__(self, app, under, focus=None, via="back"):
        super().__init__(app, under)
        self.via = via
        self.top = 0
        self.profile = (app.secrets.get("profile") or {}) if getattr(app, "home_users_n", lambda: 0)() > 1 else {}
        self.avatar = None
        url = self.profile.get("thumb")
        if url and str(url).startswith(("http://", "https://")):
            def loaded(data):
                self.avatar = avatars.round_image(data, tokens.CHIP_H)
                self.dirty = True
            self.run_bg(lambda: avatars.fetch(url), loaded)
        self.rows = self._rows()
        keys = [r[0] for r in self.rows]
        # an origin row that went away (last station removed, queue emptied): the source row
        cur = focus if focus in keys else app.source_key
        self.focus = keys.index(cur) if cur in keys else 0
        self._clamp()
        self._load_missing()

    def _load_missing(self):
        """A server whose sections are not loaded (Home not loaded yet, a failed load, a
        reconnect) loads them on a worker; its pins show when they arrive."""
        for p in list(self.app.sources.providers.values()):
            if not hasattr(p, "load_sections") or p.sections or getattr(p, "sections_busy", False):
                continue
            p.sections_busy = True

            def done(_r, p=p):
                p.sections_busy = False
                self.refresh()

            def fail(_e, p=p):
                p.sections_busy = False
            self.run_bg(p.load_sections, done, fail)

    def sources_changed(self):
        self.refresh()

    def refresh(self):
        """Sections or a server arrived while the panel is open: its pins become available."""
        key = self.rows[self.focus][0] if self.rows else None
        self.rows = self._rows()
        self.focus = next((i for i, r in enumerate(self.rows) if r[0] == key),
                          min(self.focus, len(self.rows) - 1))
        self._clamp()

    def _clamp(self):
        """Keep the focused row inside the nav window."""
        g = self.geo()
        nav = self.rows[:-1]
        if not nav or self.focus >= len(nav):
            return
        if self.focus < self.top:
            self.top = self.focus
        else:
            # Ensure focused row fits within visible pixel height.
            while self.top < self.focus and self._nav_height(self.top, self.focus + 1) > g["nav_h"]:
                self.top += 1
        self.top = max(0, min(self.top, max(0, len(nav) - 1)))

    def _row_pitch(self, r):
        return tokens.ROW_TWO_PITCH if r[2] else tokens.ROW_PITCH

    def _row_h(self, r):
        return tokens.ROW_TWO_H if r[2] else tokens.ROW_H

    def _nav_height(self, start, end):
        nav = self.rows[:-1]
        return sum(self._row_pitch(nav[i]) for i in range(start, min(end, len(nav))))

    def _rows(self):
        """[(key, title, server tag or "", down)]; Settings is drawn at the bottom."""
        src = self.app.sources
        rows = [("home", "Home", "", False), ("search", "Search", "", False)]
        if self.profile:
            rows.insert(0, ("profile", self.profile.get("title") or "Switch User", "", False))
        music = getattr(self.app, "music", None)
        self._music_on = bool(music is not None and music.active)
        if self._music_on:
            rows.append(("nowplaying", "Now Playing", "", False))
        st = self.app.settings
        libs = {(l.server_id, l.section_id): l for l in src.pinned(st)}
        names = [lib.title.casefold() for lib in libs.values()]
        self.kinds = {key: src.section_type(lib) if hasattr(src, "section_type") else ""
                      for key, lib in libs.items()}
        if src.local_images:
            for lib in libs.values():
                rows.append(((lib.server_id, lib.section_id), lib.title, "", False))
        else:
            for e in st.pin_entries():
                sid, section = e.get("server"), e.get("section")
                if sid in SPECIAL_PINS:
                    key, title = self._special_row(sid)
                    if key is not None:
                        rows.append((key, title, "", False))
                    continue
                lib = libs.get((sid, section))
                if lib is None:
                    continue
                down = bool(lib.extra.get("down"))
                duplicate = names.count(lib.title.casefold()) > 1
                tag = "Server offline" if down else src.server_name(sid) if duplicate else ""
                rows.append(((lib.server_id, lib.section_id), lib.title, tag, down))
        n = len(getattr(self.app, "vqueue", None) or [])
        if n:                                        # the local video queue
            rows.append(("vqueue", "Video Queue (%d)" % n, "", False))
        rows.append(("more", "More", "", False))
        rows.append(("settings", "Settings", "", False))
        return rows

    def _special_row(self, pin):
        """Return a visible source row for an available special pin."""
        if pin == WATCH_PIN and getattr(self.app, "watch_visible", lambda: False)():
            return "watchlist", "Watchlist"
        lu = getattr(self.app, "lineup", None)
        if pin == LIVE_PIN and lu is not None and lu.visible():
            return "livetv", "Channels"
        if pin == RADIO_PIN:
            from .. import radio
            if radio.stations():
                return "radio", "Radio"
        if pin == PLAYLIST_PIN and self.app.sources.has_playlists():
            return "playlists", "Playlists"
        return None, None

    def geo(self):
        sf = self.safe
        x0, top, y1 = sf["left"], sf["top"], 480 - sf["bottom"]
        hint_y = y1 - (24 if self.show_hints else 0)
        settings_y = hint_y - 8 - tokens.ROW_H
        div_y = settings_y - 10
        nav_h = max(tokens.ROW_PITCH, div_y - 6 - top)
        return dict(x0=x0, top=top, settings_y=settings_y, div_y=div_y, hint_y=hint_y, nav_h=nav_h)

    def _visible_end(self, g):
        nav = self.rows[:-1]
        used, i = 0, self.top
        while i < len(nav):
            h = self._row_h(nav[i])
            if i > self.top and used + h > g["nav_h"]:
                break
            used += self._row_pitch(nav[i])
            i += 1
        return i

    def handle(self, a):
        if a in (inputs.UP, inputs.DOWN):
            n = self.focus + (1 if a == inputs.DOWN else -1)
            last = len(self.rows) - 1                # Settings
            if 0 <= n <= last:
                self.focus = n
            elif not getattr(self.app, "rep", False):   # a new press wraps
                self.focus = n % len(self.rows)
            self._clamp()
            self._press = pygame.Rect(0, 0, self.column_w() + 4, 480)   # only the column changes
        elif a == inputs.RIGHT:
            self.app.pop()
        elif a == inputs.BACK:
            if getattr(self, "via", "back") == "left":
                self.app.pop()
                return
            key = self.rows[self.focus][0]
            self.app.pop()                           # cancel comes back here
            self.app.confirm_exit(on_no=lambda: self.app.open_panel(focus=key))
        elif a == inputs.OK:
            key, title, _tag, down = self.rows[self.focus]
            if down:
                name = (self.app.sources.server_name(key[0])
                        if isinstance(key, tuple) and getattr(self.app, "sources", None) else "")
                if hasattr(self.app, "toast"):
                    self.app.toast("%s is offline" % (name or title))
                return
            if key == "profile":
                self.app.open_profiles()
                return
            self.app.pop()
            if key == self.app.source_key:
                return                               # the current source: just close
            # Each page gets its row (the panel has closed): B comes back here
            if key == "search":
                self.app.open_search(panel=key)
            elif key == "nowplaying":
                self.app.open_now_playing(panel=key)
            elif key == "radio":
                from .radio import RadioScreen
                self.app.push(RadioScreen(self.app), panel=key)
            elif key == "playlists":
                from .playlists import PlaylistsScreen
                self.app.push(PlaylistsScreen(self.app), panel=key)
            elif key == "livetv":
                self.app.open_guide(panel=key)
            elif key == "vqueue":
                from .actions import open_queue
                open_queue(self.app, panel=key)
            elif key == "more":
                from .more import MoreScreen
                self.app.push(MoreScreen(self.app), panel=key)
            elif key == "settings":
                self.app.open_settings(panel=key)
            else:
                self.app.go_source(key)
        elif a == inputs.QUIT:
            self.app.quit()

    def open_options(self):
        """Menu and hold OK: the pin menu on a pin row; elsewhere nothing."""
        return self._pin_menu()

    def _pin_menu(self):
        """Menu on a pin: Pin / Unpin, Move Up, Move Down. False on other
        rows."""
        key = self.rows[self.focus][0]
        if self.app.sources.local_images:
            return False
        if key in SPECIAL_PINS:
            key = (key, 0)
        elif not isinstance(key, tuple):
            return False
        from .actions import pin_rows
        rows = pin_rows(self.app, key, self.rows[self.focus][1], after=self.refresh)
        if not rows or rows[0][0] != "Unpin":
            return False
        self.app.open_menu(rows, title=self.rows[self.focus][1].upper(), settings=False)
        return True

    def update(self):
        music = getattr(self.app, "music", None)
        if bool(music is not None and music.active) != getattr(self, "_music_on", False):
            key = self.rows[self.focus][0] if self.rows else None
            self.rows = self._rows()                 # the Now Playing row comes or goes
            self.focus = next((i for i, r in enumerate(self.rows) if r[0] == key), 0)
            self._clamp()
            self.dirty = True
        return super().update()

    def column_w(self):
        """The panel column, from the screen edge (it slides in)."""
        return self.safe["left"] + EDGE

    def scrim(self, s):
        draw.scrim(s)

    def _is_pin_focused(self):
        if not self.rows or getattr(self.app.sources, "local_images", False):
            return False
        key = self.rows[self.focus][0]
        return key in SPECIAL_PINS or isinstance(key, tuple)

    def draw(self, s):
        self.draw_under(s)
        g = self.geo()
        x0 = g["x0"]
        pad = tokens.PANEL_PAD
        panel = pygame.Rect(x0 - pad, g["top"] - pad, EDGE + pad,
                            tokens.CANVAS_H - self.safe["bottom"] - g["top"] + 2 * pad)
        draw.rounded(s, C["bg"], panel.move(4, 4), 2 * tokens.RADIUS)
        draw.panel_fill(s, panel)
        nav = self.rows[:-1]
        end = self._visible_end(g)
        y = g["top"]
        for i in range(self.top, end):
            self._row(s, i, x0, y)
            y += self._row_pitch(nav[i])
        # Scroll cues in the 16 px between the rows and the panel edge, inside the safe area.
        cue = tokens.CUE
        if self.top > 0:
            draw.triangle(s, C["text2"], x0 + W + 1, g["top"] + 4, up=True, size=cue)
        if end < len(nav):
            draw.triangle(s, C["text2"], x0 + W + 1, g["div_y"] - 18, up=False, size=cue)
        draw.rect(s, C["track"], (x0, g["div_y"], W, 2))
        self._row(s, len(self.rows) - 1, x0, g["settings_y"])
        back_lbl = "Close" if getattr(self, "via", "back") == "left" else "Exit"
        hints = ([("menu", "Edit"), ("B", back_lbl)] if self._is_pin_focused()
                 else [("B", back_lbl)])
        self.hintbar(s, hints, bounds=(x0, g["hint_y"], W))

    def _row(self, s, i, x0, y):
        key, title, tag, down = self.rows[i]
        foc = i == self.focus
        cur = key == self.app.source_key
        h = self._row_h(self.rows[i])
        r = (x0, y, W, h)
        if foc:
            draw.focus_fill(s, r)
        elif cur:
            draw.current_bar(s, r)
        color = C["ink"] if foc else C["dim"] if down else C["text"]
        ix = x0 + tokens.SPACE[2]
        iy = y + (h - tokens.PANEL_ICON) // 2
        if key == "profile" and self.avatar is not None:
            s.blit(self.avatar, (ix - 4, iy - 4))
        else:
            _icon(s, self.kinds.get(key, key), ix, iy, color)
        tx = ix + tokens.PANEL_ICON + tokens.SPACE[2]
        width = x0 + W - tx - tokens.SPACE[2]
        draw.text(s, title, "label", color, tx, y + (4 if tag else 8), w=width)
        if tag:
            draw.text(s, tag, "small", C["ink"] if foc else C["text2"], tx, y + 28, w=width)


def _icon(s, kind, x, y, col):
    """Each destination uses a 24 pixel symbol."""
    from ..overlay import icon
    def path(*points):
        pygame.draw.lines(s, col, False, [(x + a, y + b) for a, b in points], 3)

    if kind == "home":
        path((1, 12), (12, 2), (23, 12))
        path((5, 10), (5, 20), (19, 20), (19, 10))
    elif kind == "search":
        pygame.draw.circle(s, col, (x + 10, y + 10), 8, 3)
        path((16, 16), (22, 22))
    elif kind in ("show", "livetv"):
        pygame.draw.rect(s, col, (x + 1, y + 4, 22, 14), 2, border_radius=3)
        draw.rect(s, col, (x + 6, y + 20, 12, 2))
    elif kind == "artist":
        path((8, 18), (8, 6), (20, 4), (20, 16))
        for dx, dy in ((5, 18), (17, 16)):
            pygame.draw.circle(s, col, (x + dx, y + dy), 4)
    elif kind == "settings":
        for dy, dx in ((6, 8), (12, 16), (18, 10)):
            draw.rect(s, col, (x + 2, y + dy, 20, 2))
            draw.rect(s, col, (x + dx - 2, y + dy - 2, 4, 6))
    elif kind == "profile":
        pygame.draw.circle(s, col, (x + 12, y + 6), 5)
        pygame.draw.rect(s, col, (x + 3, y + 14, 18, 8), border_radius=4)
    else:
        name = {"watchlist": "bookmark", "playlists": "queue", "vqueue": "queue",
                "more": "more", "nowplaying": "play", "radio": "visualizer"}.get(kind, "trailer")
        icon(s, name, x, y, col)
