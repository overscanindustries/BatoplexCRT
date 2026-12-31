"""Search with a six-column keyboard beside grouped results."""
import pygame

from .. import anim, draw, inputs, tokens
from ..search import SearchSession
from ..tokens import C
from . import Screen, ep_code
from .keys import ROWS, SIDE, SYM_ROWS, draw_field, keys_top

PW, PH = tokens.SEARCH["poster"]
PITCH = PW + tokens.SPACE[2]
MAX_LEN = 40
SEARCHING_AFTER_S = 0.5


class SearchScreen(Screen):
    name = "SEARCH"
    takes_text = True
    takes_backspace = True

    @property
    def ok_on_press(self):
        """The keys act at once; the results keep hold OK (their menus)."""
        return self.zone == "keys"

    def __init__(self, app):
        super().__init__(app)
        self.q = ""
        self.zone = "keys"           # keys | results | recent | error
        self.kr = self.kc = 0
        self.typing = self.sym = False
        self._auto_results = False
        self.g = 0                   # focused result group
        self.win = {}                # group key -> first poster in view
        self.rf = 0                  # focused recent row
        self.fade_img = None         # the old poster row while the new one fades in
        self.fade = anim.Anim(tokens.ROW_FADE, anim.LINEAR)      # its alpha, 255 to 0
        self._band = None
        self.dirty = True
        self._new_session()

    # ------------------------------------------------------------ data
    def _new_session(self):
        app = self.app
        self.gen0 = app.src_gen
        self.session = SearchSession(
            lambda: app.sources.search_providers(app.settings) if app.sources else [],
            self._run, on_auth=app.auth_lost)
        if self.q:
            self.session.set_query(self.q)

    def _run(self, fn, done, fail):
        """Screen.run_bg, but a reply is dropped when this screen closed or the sources changed
        (sign-out, profile switch, reconnect)."""
        gen, sess = self.gen0, self.session

        def ok():
            return (self in self.app.stack and gen == self.app.src_gen
                    and sess is self.session)
        def deliver(callback, value):
            if not ok():
                return
            callback(value)
            # Input can arrive before update() in this frame.
            if ok() and self._sync_rows():
                self.dirty = True
        self.run_bg(fn, lambda r: deliver(done, r), lambda e: deliver(fail, e))

    def _target_ids(self):
        app = self.app
        try:
            return [sid for sid, _p in app.sources.search_providers(app.settings)]
        except Exception:
            return []

    def browse_filter_changed(self):
        self.session.retry()

    def sources_changed(self):
        """A server joined or the pins changed: search again only when the servers to ask
        changed. The results on screen stay until the new ones land."""
        if self._target_ids() == self.session.order or not self.session.started:
            return
        old = self.session
        self._new_session()
        self.session.rows, self.session.state = old.rows, old.state
        self.session.retry()

    @property
    def rows(self):
        return self.session.rows

    @property
    def group(self):
        return self.rows[self.g] if self.rows and self.g < len(self.rows) else None

    @property
    def item(self):
        row = self.group
        return row.items[min(row.focus, len(row.items) - 1)] if row and row.items else None

    def recent(self):
        return self.app.settings.recent_searches()

    def _save_recent(self):
        q = self.q.strip()
        if not q:
            return
        st = self.app.settings
        st.add_recent_search(q)
        try:
            st.save()
        except OSError:
            pass

    def _confirm_clear_recent(self):
        from .system import ConfirmDialog
        self.app.overlay(ConfirmDialog(self.app, self, "Clear recent searches?", "Clear",
                                       self._clear_recent))

    def _clear_recent(self):
        self.app.settings.clear_recent_searches()
        try:
            self.app.saved(self.app.settings.save())
        except OSError:
            pass
        if self.zone == "recent":
            self.zone = "keys"
        self.dirty = True

    def _set_query(self, q):
        q = q[:MAX_LEN]
        if q == self.q:
            return
        self.q = q
        self.session.set_query(q)
        if not self.rows:
            self.g = 0
            self.fade_img = None
            self.zone = "keys"
        self.dirty = True

    def _type(self, c):
        if c == " " and (not self.q or self.q.endswith(" ")):
            return                         # no leading or double spaces
        self._set_query(self.q + c)

    def _delete(self):
        self._set_query(self.q[:-1])

    def _rows_changed(self, old_key, old_id):
        """Keep the focus on the same item (server + id) when late results land."""
        rows = self.rows
        if not rows:
            self.g = 0
            if self.zone == "results":
                self.zone = "keys"
            return
        keys = [r.key for r in rows]
        self.g = keys.index(old_key) if old_key in keys else 0
        row = rows[self.g]
        idx = next((i for i, it in enumerate(row.items) if (it.server_id, it.id) == old_id), None)
        row.focus = idx if idx is not None else 0
        for group in rows:
            self._clamp_window(group)
        if self._auto_results and self.zone == "keys":
            self._auto_results = False
            self._enter_results()

    def apply_files(self, files, exact=False, reload=True):
        for f in files:
            w = f["watched"] if exact else (f["watched"] or None)
            self.update_item(f["item_id"], f["position_ms"], w, f.get("server_id"))
        self.dirty = True

    def update_item(self, item_id, view_offset_ms=None, watched=None, server_id=None):
        for row in self.rows:
            for it in row.items:
                if it.id == item_id and server_id in (None, it.server_id):
                    if view_offset_ms is not None:
                        it.view_offset_ms = view_offset_ms
                    if watched is not None:
                        it.watched = watched

    # ------------------------------------------------------------ menu
    @property
    def menu_title(self):
        it = self.item if self.zone == "results" else None
        return it.hero_title if it else ""

    def menu_items(self):
        if self.zone == "recent":
            return [("Clear Recent Searches", self._confirm_clear_recent)]
        if self.zone != "results":
            return []
        it = self.item
        rows = []
        if it is not None and it.type in ("artist", "album", "track"):
            from .library import music_rows
            return music_rows(self, it)
        if it is not None and it.type in ("movie", "episode"):
            rows.append(("Mark as Unplayed" if it.watched else "Mark as Played",
                         lambda: self.app.mark_watched(it, not it.watched)))
        if it is not None and it.type == "episode" and it.show_id:
            rows.append(("Go to Show", lambda: self.app.go_to_show(it)))
        from .actions import item_rows
        return rows + item_rows(self, it)

    # ------------------------------------------------------------ input
    def destination(self):
        """The selectable group beside the keyboard."""
        if self.rows:
            return "results"
        if not self.q and self.recent():
            return "recent"
        if self.session.state == "error" and len(self.q.strip()) >= self.session.min_len:
            return "error"
        return None

    def handle(self, a):
        self.dirty = True
        self._handle(a)
        self._remember()

    def _handle(self, a):
        if a.startswith(inputs.CHAR):
            self._type(a[len(inputs.CHAR):])
            self.zone, self.typing = "keys", True
            return
        if a == inputs.BACKSPACE:
            self.zone = "keys"
            self._delete()
            return
        if self.zone == "keys" and a == inputs.X:
            self._delete()
            return
        if self.zone == "keys" and a == inputs.Y:
            self._type(" ")
            return
        if a == inputs.BACK:
            self.app.back()
            return
        if self.zone == "keys":
            self._keys(a)
        elif self.zone == "results":
            self._results(a)
        elif self.zone == "error":
            if a in (inputs.UP, inputs.LEFT):
                self.zone = "keys"
            elif a == inputs.OK:
                self.session.retry()
                self.zone = "keys"
        else:
            self._recent(a)

    def _keys(self, a):
        if a in (inputs.LB, inputs.RB):
            self.sym = not self.sym
            self.typing = False
            return
        if self.typing:
            if a in (inputs.DOWN, inputs.OK) and self.destination():
                self._enter_results()
            elif a in (inputs.LEFT, inputs.RIGHT, inputs.UP, inputs.DOWN):
                self.typing = False
            return
        cols = 3 if self.kr == 6 else 6
        if a == inputs.LEFT:
            self.kc = (self.kc - 1) % cols
        elif a == inputs.RIGHT:
            if self.kc == cols - 1 and self.destination():
                self._enter_results()
            else:
                self.kc = (self.kc + 1) % cols
        elif a == inputs.UP and self.kr:
            if self.kr == 6:
                self.kc *= 2
            self.kr -= 1
        elif a == inputs.DOWN:
            if self.kr == 6:
                if self.destination():
                    self._enter_results()
            else:
                self.kr += 1
                if self.kr == 6:
                    self.kc //= 2
        elif a == inputs.OK:
            if self.kr != 6:
                self._type(self._letters()[6 * self.kr + self.kc])
            elif self.kc == 0:
                self._type(" ")
            elif self.kc == 1:
                self._delete()
            else:
                self._set_query("")

    def _letters(self):
        return "".join(SYM_ROWS if self.sym else ROWS)

    def _enter_results(self):
        self.typing = False
        z = self.destination()
        if z == "results":
            self.zone = "results"
            self.g = min(self.g, len(self.rows) - 1)
            row = self.group
            row.focus = min(row.focus, len(row.items) - 1)
            self._clamp_window(row)
        elif z == "recent":
            self.zone, self.rf = "recent", 0
        elif z == "error":
            self.zone = "error"

    def _results(self, a):
        row = self.group
        if row is None:
            self.zone = "keys"
            return
        if a == inputs.LEFT and row.focus == 0:
            self.kc = 2 if self.kr == 6 else 5
            self.zone = "keys"
        elif a in (inputs.LEFT, inputs.RIGHT, inputs.LT, inputs.RT):
            page = tokens.SEARCH["cols"]
            step = {inputs.LEFT: -1, inputs.RIGHT: 1, inputs.LT: -page, inputs.RT: page}[a]
            row.focus = max(0, min(len(row.items) - 1, row.focus + step))
            self._clamp_window(row)
        elif a in (inputs.UP, inputs.DOWN):
            n = self.g + (-1 if a == inputs.UP else 1)
            if n < 0:
                self.zone = "keys"
            elif n < len(self.rows):
                self._fade_row()
                self.g = n
                self._clamp_window(self.rows[n])
        elif a == inputs.OK:
            it = self.item
            if it is not None:
                self._save_recent()
                self.app.open_item(it)

    def _recent(self, a):
        lst = self.recent()
        if not lst:
            self.zone = "keys"
            return
        self.rf = min(self.rf, len(lst) - 1)
        if a == inputs.LEFT:
            self.zone = "keys"
        elif a == inputs.UP:
            if self.rf == 0:
                self.zone = "keys"
            else:
                self.rf -= 1
        elif a == inputs.DOWN and self.rf < len(lst) - 1:
            self.rf += 1
        elif a == inputs.OK:
            self.zone = "keys"
            self._auto_results = True
            self._set_query(lst[self.rf])
            if self.rows:
                self._auto_results = False
                self._enter_results()

    def _clamp_window(self, row):
        w = self.win.get(row.key, 0)
        if row.focus < w:
            w = row.focus
        elif row.focus >= w + tokens.SEARCH["cols"]:
            w = row.focus - tokens.SEARCH["cols"] + 1
        self.win[row.key] = max(0, w)

    def _fade_row(self):
        g = self.geo()
        r = pygame.Rect(g["x0"], g["label_y"], g["x1"] - g["x0"], g["y1"] - g["label_y"])
        try:
            self.fade_img = self.app.canvas.subsurface(r).copy()
            self.fade.start(255, 0)
        except (ValueError, AttributeError):
            self.fade_img = None

    # ------------------------------------------------------------ update
    def _remember(self):
        """The focus identity, for when new results land (they land between frames)."""
        row, it = self.group, self.item
        self._seen = self.rows
        self._fkey = row.key if row else None
        self._fid = (it.server_id, it.id) if it else None

    def _sync_rows(self):
        if self.rows is getattr(self, "_seen", None):
            return False
        self._rows_changed(getattr(self, "_fkey", None), getattr(self, "_fid", None))
        self._remember()
        return True

    def update(self):
        if self.app.src_gen != self.gen0:
            self._new_session()
        changed = self.session.tick()
        changed = self._sync_rows() or changed
        fading = self.fade_img is not None
        if fading and not self.fade.active:
            self.fade_img = None
        self._prefetch()
        # "Searching…" shows after a wait: one redraw when it comes (not one each field).
        show = (self.session.state == "searching" and not self.rows
                and self.session.elapsed() >= SEARCHING_AFTER_S)
        if show != getattr(self, "_searching", False):
            self._searching, changed = show, True
        d, self.dirty = self.dirty, False
        self._band = None
        if fading and not (d or changed):
            g = self.geo()                           # only the row fade: its rows
            self._band = pygame.Rect(0, g["label_y"], 641, 480 - g["label_y"])
        return d or changed or fading

    def band(self):
        return self._band

    def _prefetch(self):
        cache = self.app.images
        if cache is None:
            return
        gain = tokens.GAIN
        for gi, row in enumerate(self.rows[self.g:self.g + 2]):
            w = self.win.get(row.key, 0)
            for it in row.items[w:w + 5]:
                h = PW if it.type in ("artist", "album", "track") else PH
                cache.prefetch(it.poster, PW, h, gain["unfocused"])
                if gi == 0:
                    cache.prefetch(it.poster, PW, h, gain["art"])
        if self.zone == "results" and self.item and self.item.logo and self.app.settings["title_logos"]:
            cache.prefetch(self.item.logo, *tokens.LOGO)

    # ------------------------------------------------------------ geometry
    def geo(self):
        sf = self.safe
        x0, x1, T = sf["left"], 640 - sf["right"], sf["top"]
        y1 = 480 - sf["bottom"] - (tokens.HOME["hint_space"] if self.show_hints else 0)
        top = keys_top(T)
        kp = min(tokens.ROW_H, draw.even((y1 - top) // 7))
        results = x1 - 3 * PITCH + tokens.SPACE[2]
        pitch = (results - x0 - tokens.SPACE[2]) // 6
        return dict(left=x0, x0=results, x1=x1, T=T, y1=y1, kp=kp, keys_top=top,
                    pitch=pitch, label_y=top, poster_y=top + tokens.CHIP_H,
                    show_hints=self.show_hints)

    def key_rect(self, r, c, g=None):
        g = g or self.geo()
        pitch = g["pitch"] * (2 if r == 6 else 1)
        return pygame.Rect(g["left"] + c * pitch, g["keys_top"] + r * g["kp"],
                           pitch - 4, g["kp"] - 4)

    # ------------------------------------------------------------ draw
    def draw(self, s):
        g = self.geo()
        draw.background(s)
        self._draw_field(s, g)
        self._draw_keys(s, g)
        if self.rows:
            self._draw_posters(s, g)
            if self.fade_img is not None and self.fade.active:
                self.fade_img.set_alpha(int(self.fade.value))
                s.blit(self.fade_img, (g["x0"], g["label_y"]))
        elif not self.q:
            self._draw_recent(s, g)
        else:
            self._draw_state(s, g)
        if self.zone == "results":
            hints = ([("A", "Open"), ("menu", "Options"), ("B", "Back")] if not self.is_pad
                     else [("A", "Open"), ("LT", "Skip"), ("menu", "Options"), ("B", "Back")])
        elif self.zone == "recent":
            hints = [("A", "Search"), ("menu", "Clear"), ("B", "Back")]
        elif self.zone == "error":
            hints = [("A", "Retry"), ("B", "Back")]
        else:
            hints = ([("A", "Select"), ("X", "Delete"), ("Y", "Space"), ("B", "Back")]
                     if self.is_pad else [("A", "Select"), ("B", "Back")])
        if g["show_hints"]:
            self.hintbar(s, hints)

    def _draw_field(self, s, g):
        draw_field(s, g["left"], g["x1"], g["T"], self.q, "Search", scr=self)

    def _draw_keys(self, s, g):
        letters = self._letters()
        for row in range(7):
            labels = SIDE if row == 6 else letters[row * 6:row * 6 + 6]
            for col, label in enumerate(labels):
                r = self.key_rect(row, col, g)
                focus = self.zone == "keys" and not self.typing and (row, col) == (self.kr, self.kc)
                draw.rounded(s, C["focus"] if focus else C["raised"], r)
                draw.text(s, label, "small" if row == 6 else "body",
                          C["ink"] if focus else C["text"], r.x, r.centery - 12, w=r.w, align="center")

    def _focus_text(self, it):
        if it.type in ("album", "track"):
            parts = [it.title, it.artist]
        elif it.type == "episode":
            parts = [it.show_title or it.title, ep_code(it), it.title]
        else:
            parts = [it.title, str(it.year) if it.year else ""]
        src = self.app.sources
        if src is not None and it.server_id and it.server_id != src.home_id:
            parts.append(src.server_name(it.server_id))      # another server's item
        return " • ".join(p for p in parts if p)

    def _draw_posters(self, s, g):
        from .views import MUSIC_TYPES, music_cell, poster
        cache = self.app.images
        x0, width = g["x0"], g["x1"] - g["x0"]
        clip = s.get_clip()
        y = g["label_y"]
        s.set_clip(clip.clip((x0, y, width, g["y1"] - y)))
        for i, row in enumerate(self.rows[self.g:self.g + 2]):
            if y + tokens.TYPE["home_row"][2] > g["y1"]:
                break
            start = self.win.get(row.key, 0)
            if not i:
                if start:
                    draw.triangle_left(s, C["text2"], g["x1"] - 3 * tokens.CUE, y + 6)
                if start + tokens.SEARCH["cols"] < len(row.items):
                    draw.triangle_right(s, C["text2"], g["x1"] - tokens.CUE, y + 6)
            draw.text(s, row.title, "home_row", C["text"] if not i else C["text2"], x0, y,
                      w=width - 4 * tokens.CUE if not i else width)
            y += tokens.CHIP_H
            if g["y1"] - y < tokens.HOME["min_preview"]:
                break
            for j, it in enumerate(row.items[start:start + tokens.SEARCH["cols"]]):
                foc = not i and self.zone == "results" and start + j == row.focus
                square = it.type in MUSIC_TYPES
                img = cache.get(it.poster, PW, PW if square else PH,
                                tokens.GAIN["art" if foc else "unfocused"]) if cache else None
                rect = pygame.Rect(x0 + j * PITCH, y, PW, PH)
                if square:
                    music_cell(s, it, rect, img, foc)
                else:
                    poster(s, it, rect, img)
                    if foc:
                        draw.home_frame(s, rect)
            y += PH + tokens.SPACE[1]
            if not i and self.item:
                draw.text(s, self._focus_text(self.item), "small", C["text2"], x0, y, w=width)
            y += tokens.ROW_H
        s.set_clip(clip)

    def _draw_recent(self, s, g):
        lst = self.recent()
        x0 = g["x0"]
        if not lst:                      # Stock shows a line, not a blank
            draw.text(s, "Search movies, shows and music", "body", C["text2"], x0,
                      g["label_y"], w=g["x1"] - x0)
            return
        draw.text(s, "Recent Searches", "label", C["text"], x0, g["label_y"])
        for i, q in enumerate(lst):
            y = g["poster_y"] + i * tokens.ROW_COMPACT_PITCH
            draw.row_compact(s, (x0, y, g["x1"] - x0), None, q, nw=0,
                             focused=self.zone == "recent" and i == self.rf)

    def _draw_state(self, s, g):
        st = self.session.state
        x0, y = g["x0"], g["poster_y"]
        if len(self.q.strip()) < self.session.min_len:
            if self.q.strip():
                draw.text(s, "Type at least %d characters" % self.session.min_len, "small",
                          C["dim"], x0, y, w=g["x1"] - x0)
            return
        if st == "error":
            head, line = "Can't reach the server", self.retry_line
            draw.state(s, x0, y, g["x1"] - x0, head, line)
            if self.zone == "error":
                draw.button(s, (x0, y + 72, draw.button_w("Retry"), tokens.CTRL_H),
                            "Retry", focused=True)
            return
        elif self.session.due is not None or st == "idle":
            return                         # typing: the old state would flash
        elif st == "searching":
            if self.session.elapsed() < SEARCHING_AFTER_S:
                return
            head, line = "Searching…", ""
        else:
            head, line = "No results", 'Nothing found for "%s"' % self.q.strip()
        draw.state(s, x0, y, g["x1"] - x0, head, line or None)
