"""Home with a scrolling preview, plus the rows embedded in Library and Details."""

import time
from dataclasses import replace

import pygame

from .. import anim, draw, fonts, inputs, tokens
from ..tokens import C, HOME
from . import Screen, ep_code, meta_line, shelves
from .shelves import SQUARE

PW, PH = HOME["poster"]
FW, FH = HOME["embedded_f"]
MW, MH = HOME["poster_mid"]
BACKDROP_WAIT = tokens.SETTLE     # ms on an item before its backdrop shows
BW, BH = tokens.BACKDROP
POSTER_CELL = {"pw": PW, "ph": PH, "fw": FW, "fh": FH, "pitch": HOME["pitch"], "round": False}
LIVE_ROW = "on_now"


def _thumb(e, kind):
    """The Plex image ref of a tape entry: the show's for an episode, else its own."""
    mid = e.group.split("/", 1)[1] if e.type == "episode" and "/" in e.group else e.id
    path = "/library/metadata/%s/%s" % (mid, kind)
    return "%s|%s" % (e.server, path) if e.server else path


def live_row(lineup, now):
    """(Row or None, due): On Right Now from the lineup tapes (memory only). due: the epoch of
    the first airing end, when the row changes, or None."""
    from .. import lineup as lu
    from ..model import Item, Row
    items, due = [], None
    for d in lineup.on_now(now):
        e = d["entry"]
        num = lu.num(d["number"])
        dur = max(1, d["end"] - d["start"])
        items.append(Item(
            id=d["cid"], type="channel", title=lu.prog_title(e), poster=_thumb(e, "thumb"),
            art=_thumb(e, "art"), duration_ms=int(dur * 1000),
            view_offset_ms=int(d["frac"] * dur * 1000),
            extra={"cid": d["cid"], "number": num, "offline": d["offline"],
                   "prefix": "%s %s" % (num, d["name"]), "end": d["end"]}))
        due = d["end"] if due is None else min(due, d["end"])
    return (Row(LIVE_ROW, "On Right Now", items) if items else None), due


class HomeScreen(Screen):
    def __init__(self, app, title="Home", rows=None, loader=None, library=None, root=None,
                 top_extra=0, embedded=False, backdrop=True, video_tabs=False):
        super().__init__(app)
        # The parent library draws the tabs in the space above the rows.
        self.top_extra = top_extra
        self.embedded = embedded
        # backdrop=False (the detail page rows): no backdrops of its
        # own and no background draws; the parent draws the page backdrop and its scrim.
        self.backdrop = backdrop
        self.browse = video_tabs or (backdrop and not embedded and library is None)
        self.scroll = anim.Anim(tokens.BASE, q=tokens.Q_Y, min_step=tokens.MIN_STEP_Y)
        self._round = {}              # (ref, d, gain) -> round cut of a person image
        self.root = (library is None) if root is None else root    # a source in the side panel
        self.name = title
        self.rows = rows or []
        self._base = list(self.rows)  # the loaded rows, without On Right Now
        self._live_sig = self._live_due = None
        self.loader = loader          # callable -> rows (runs on a worker)
        self.library = library
        self.r = 0
        # The row slides 117 ms (ease-out, 4 px steps, 8 px at least); the
        # value is the offset of the row from its place.
        self.slide = anim.Anim(tokens.FAST, anim.EASE_OUT, q=tokens.Q_X,
                               min_step=tokens.MIN_STEP_X)
        self.fade_img = None          # snapshot of the poster row for the row crossfade
        self.row_fade = anim.Anim(tokens.ROW_FADE, anim.LINEAR)     # its alpha, 255 to 0
        self.back_cur = None          # backdrop shown now
        self.back_old = None
        self.back_fade = anim.Anim(tokens.SLOW, anim.LINEAR)        # back_cur alpha, 0 to 255
        self.back_ref = None
        self._settle()
        self._band = None
        self._channel_line = None
        self.loading = loader is not None and not rows
        self.error = None
        self._prepare_background()
        if self.loading:
            self.reload()

    # ------------------------------------------------------------ data
    def reload(self, keep_focus=False):
        # A generation: when loads overlap, only the newest one lands.
        self.loading = True
        self.load_gen = gen = getattr(self, "load_gen", 0) + 1

        def done(rows):
            if gen != self.load_gen:
                return
            self.loading = False
            self.error = None
            self.set_rows(rows, keep_focus)

        def fail(e):
            if gen != self.load_gen:
                return
            self.loading = False
            if not self.rows:
                self.error = str(e)              # the log has it (Screen.run_bg); not shown
        self.run_bg(self.loader, done, fail)

    def browse_filter_changed(self):
        if self.loader:
            self.reload(keep_focus=True)

    def mark_stale(self):
        """Music played on the home server. Home loads again, keeping the
        focus, now if it shows (under a menu too), else when it shows again (on_resume)."""
        self.stale = True
        top = self.app.top if self.app.stack else None
        if top is self or getattr(top, "under", None) is self:
            self.on_resume()

    def on_resume(self, result=None):
        if getattr(self, "stale", False) and self.loader:
            self.stale = False
            self.reload(keep_focus=True)
        self._live_refresh()

    # -- On Right Now (Live TV): from the lineup tapes, on the UI thread
    def _live_on(self):
        app = self.app
        src = getattr(app, "sources", None)
        return (getattr(self, "root", False) and self.library is None and self.loader is not None
                and not self.embedded and src is not None and not src.local_images
                and getattr(app, "lineup", None) is not None and app.settings.live_home())

    def _with_live(self, rows):
        """rows with On Right Now below Continue Watching (else first), when it has a channel."""
        rows = [r for r in rows if r.key != LIVE_ROW]
        self._live_due = None
        if not self._live_on():
            return rows
        row, self._live_due = live_row(self.app.lineup, time.time())
        if row is None:
            return rows
        k = next((i + 1 for i, r in enumerate(rows) if r.key == "continue"), 0)
        return rows[:k] + [row] + rows[k:]

    def _live_sig_now(self):
        lu = getattr(self.app, "lineup", None)
        return (getattr(lu, "version", None), self._live_on())

    def _live_refresh(self):
        self._live_sig = self._live_sig_now()
        old = [r for r in getattr(self, "rows", []) if r.key == LIVE_ROW]
        if not old and not self._live_sig[1]:
            return                                   # no row before or after
        if self.loading and not self._base:
            return                                   # Home shows "Loading…" first
        rows = self._with_live(self._base)
        new = [r for r in rows if r.key == LIVE_ROW]
        if old or new:
            self._set(rows, True)

    def set_rows(self, rows, keep_focus=True):
        """Replace the loaded rows; On Right Now joins them."""
        self._base = list(rows)
        self._live_sig = self._live_sig_now()
        self._set(self._with_live(rows), keep_focus)

    def _set(self, rows, keep_focus=True):
        """Replace rows; keep the current row (by key) and the focused item (by server and id)."""
        previous = self.focus_identity() if keep_focus else None
        if keep_focus and self.rows:
            cur_key = self.rows[self.r].key if self.r < len(self.rows) else None
            old = {row.key: row for row in self.rows}
            for row in rows:
                o = old.get(row.key)
                if not o or not o.items:
                    continue
                f = o.items[min(o.focus, len(o.items) - 1)]
                fid = (f.server_id, f.id)                # item ids repeat across servers
                idx = next((i for i, it in enumerate(row.items)
                            if (it.server_id, it.id) == fid), None)
                row.focus = idx if idx is not None else min(o.focus, max(0, len(row.items) - 1))
            keys = [row.key for row in rows]
            self.r = keys.index(cur_key) if cur_key in keys else min(self.r, max(0, len(rows) - 1))
        else:
            self.r = 0
        self.rows = [row for row in rows if row.items]
        if self.scroll.value:
            self.scroll.set(0)
        if not self.rows:
            self.back_ref = self.back_cur = self.back_old = self.fade_img = None
            self.back_fade.set(255)
        self.r = min(self.r, max(0, len(self.rows) - 1))
        self._settle(keep_logo=previous == self.focus_identity())
        self.anim = True

    def apply_files(self, files, exact=False, reload=True):
        for f in files:
            w = f["watched"] if exact else (f["watched"] or None)
            self.update_item(f["item_id"], f["position_ms"], w, f.get("server_id"))
        if reload and self.loader:
            self.reload(keep_focus=True)

    def update_item(self, item_id, view_offset_ms=None, watched=None, server_id=None):
        for row in self.rows:
            for it in row.items:
                if it.type in ("person", "clip", "channel"):
                    continue                  # a tag id can equal a media id
                if it.id == item_id and server_id in (None, it.server_id):
                    if view_offset_ms is not None:
                        it.view_offset_ms = view_offset_ms
                    if watched is not None:
                        it.watched = watched

    @property
    def menu_title(self):
        it = self.item
        return it.hero_title if it else ""

    def menu_items(self):
        """The focused item: Mark as Played / Unplayed, Go to Show (Plex long-press menu)."""
        it = self.item
        rows = []
        if it is not None and it.type == "channel":
            cid = it.extra["cid"]
            return [("Open Guide", lambda: self.app.open_guide(focus=cid))]
        if it is not None and it.type in ("movie", "episode"):
            rows.append(("Mark as Unplayed" if it.watched else "Mark as Played",
                         lambda: self.app.mark_watched(it, not it.watched)))
        if it is not None and self.row.key == "continue" and it.type in ("movie", "episode"):
            rows.append(("Remove from Continue Watching", lambda: self._remove_continue(it)))
        if it is not None and it.type == "episode" and it.show_id:
            rows.append(("Go to Show", lambda: self.app.go_to_show(it)))
        if it is not None and it.type in ("artist", "album", "track"):
            from .library import music_rows         # Play, Shuffle, Play Next, Add to Queue
            rows += music_rows(self.scr_for_bg(), it)
        elif it is not None and it.type == "station":
            rows.append(("Play", lambda: self.app.open_item(it)))
        elif it is not None:
            from .actions import item_rows
            rows += item_rows(self.scr_for_bg(), it)
        return rows

    def _remove_continue(self, it):
        app = self.app
        provider = app.sources.strict(it.server_id)
        if provider is None:
            app.toast("Server offline")
            return
        gen = app.src_gen

        def done(_):
            if gen != app.src_gen:
                return
            # Home can be replaced while the server handles the request.
            homes = [scr for scr in app.stack if isinstance(scr, HomeScreen) and scr.library is None]
            for home in homes or [self]:
                home._forget_continue(it)
            app.toast("Removed from Continue Watching")

        def fail(_):
            if gen == app.src_gen:
                app.toast("Could not remove from Continue Watching")
        self.run_bg(lambda: provider.remove_continue(it), done, fail)

    def _forget_continue(self, it):
        rows = []
        for row in self._base:
            if row.key == "continue":
                items = [i for i in row.items if (i.server_id, i.id) != (it.server_id, it.id)]
                row = replace(row, items=items, total=len(items))
            if row.items:
                rows.append(row)
        self.set_rows(rows)
        if self.loading and self.loader:
            # Replace an older request that can still include the removed item.
            self.reload(keep_focus=True)

    def scr_for_bg(self):
        """The screen that runs a worker for a menu row: an embedded view's parent library
        screen is the one in the stack."""
        return self.app.top if self.embedded and self.app.top is not None else self

    @property
    def row(self):
        return self.rows[self.r] if self.rows else None

    @property
    def item(self):
        row = self.row
        if not row or not row.items:
            return None
        return row.items[min(row.focus, len(row.items) - 1)]

    def _maybe_page(self, row):
        more = getattr(row.loader, "has_more", len(row.items) < row.total)
        if row.loader and not row.loading and more and \
                row.focus >= len(row.items) - 6:
            row.loading = True
            start = len(row.items)

            def done(items):
                row.loading = False
                have = {i.id for i in row.items}
                new = [i for i in items if i.id not in have]
                row.items.extend(new)
                if not new:
                    if getattr(row.loader, "has_more", False):
                        self._maybe_page(row)
                    else:
                        row.total = len(row.items)
                r = self._row_rect()                 # new cells show only in the row
                old = self.__dict__.get("_press")
                self._press = r if old is None else r.union(old)
            def fail(e):
                row.loading = False
            self.run_bg(lambda: row.loader(start, 48), done, fail)

    # ------------------------------------------------------------ input
    def handle(self, a):
        if self.error and a == inputs.OK:
            if hasattr(self.app, "toast"):
                self.app.toast("Connecting…")
            self.app.reconnect(self)
            return
        if a == inputs.BACK:
            if self.root:
                self.app.open_panel()                  # B opens the panel, B again exits
            else:
                self.app.pop()
            return
        if a in (inputs.LB, inputs.RB) and self.root:
            self.app.next_source(-1 if a == inputs.LB else 1)
            return
        if a == inputs.Y and self.root and not self.embedded:
            self.app.open_search()
            return
        row = self.row
        if not row:
            return
        if a in (inputs.LEFT, inputs.RIGHT):
            step = -1 if a == inputs.LEFT else 1
            n = row.focus + step
            if n < 0 and self.root:
                self.app.open_panel(via="left")        # Left at the row start: the panel
                return
            if 0 <= n < len(row.items):
                row.focus = n
                # A new press while the row slides starts again from the offset shown.
                self.slide.start(self.slide.value + self.cell(row)["pitch"] * step, 0)
                self._settle()
                self._press = self._move_rect()
                self._maybe_page(row)
            elif step > 0:
                self._maybe_page(row)
        elif a in (inputs.UP, inputs.DOWN):
            n = self.r + (-1 if a == inputs.UP else 1)
            if 0 <= n < len(self.rows):
                if self.browse:
                    self.scroll.start(self.scroll.value + (n - self.r) * self._geo()["step"], 0)
                else:
                    self.fade_img = self.app.canvas.subsurface(self._row_rect()).copy()
                    self.row_fade.start(255, 0)
                self.r = n
                self.slide.set(0)
                self._settle()
                self._press = self._move_rect()
                self._maybe_page(self.rows[n])
        elif a == inputs.OK:
            it = self.item
            if it and it.type == "channel":
                if it.extra.get("offline"):
                    self.app.toast("Server not available")
                else:
                    self.app.tune(it.extra["cid"])
            elif it:
                self.app.open_item(it)

    # ------------------------------------------------------------ geometry
    def cell(self, row=None):
        """The cell of a row: a poster (Home), or a detail page cell by item type."""
        row = row or self.row
        t = row.items[0].type if row and row.items else None
        return tokens.DETAIL_ROWS.get(t) or POSTER_CELL

    def _geo(self):
        if self.browse:
            return shelves.geometry(self.safe, self.show_hints, self.top_extra)
        sf, H = self.safe, tokens.HOME
        hint_pad = 32 if self.show_hints else H["row_bottom_inset"]
        bottom = 480 - sf["bottom"] - hint_pad   # outline ends 4 px inside safe
        ftop = bottom - FH
        label_y = ftop - H["gap_label_row"] - 24
        meta_y = label_y - H["gap_hero_row"] - 24
        title_bottom = meta_y - H["gap_title_meta"]
        return dict(x=sf["left"], bottom=bottom, ftop=ftop, label_y=label_y, meta_y=meta_y,
                    title_bottom=title_bottom,
                    title_min_top=sf["top"] + 24 + H["hero_top_min"] + self.top_extra)

    def _row_rect(self):
        g = self._geo()
        if self.browse:
            return pygame.Rect(0, g["label_y"], tokens.MODE_W, g["end"] - g["label_y"])
        return pygame.Rect(0, g["ftop"] - 6, 641, FH + 12)

    def _move_rect(self):
        """A focus move changes the title, the meta line, the row labels and the row: every
        row from the hero's top (16 px of room above the highest title line for glyphs that
        rise above their line box) to the row's bottom. The backdrop waits for the settle."""
        g = self._geo()
        top = min(g["title_min_top"], g["meta_y"]) - 16
        r = self._row_rect()
        return pygame.Rect(0, top, 641, r.bottom - top)

    # ------------------------------------------------------------ update/draw
    def _on_screen(self, row):
        """The cell offsets from the focus (k) whose cell shows on screen when the row rests,
        with the x of _draw_row and _draw_cells."""
        g = self._geo()
        if self.browse:
            return range((g["right"] - g["x"] - 1) // HOME["pitch"] + 1)
        spec = tokens.DETAIL_ROWS.get(row.items[0].type) if row.items else None
        cw, pw, pitch = (spec["fw"], spec["pw"], spec["pitch"]) if spec else (FW, PW,
                                                                                tokens.HOME["pitch"])
        x0 = g["x"]
        out = set()
        for k in range(-2, 6):
            if k == 0:
                x, w = x0, cw
            elif k > 0:
                x, w = x0 + cw + tokens.HOME["gap"] + (k - 1) * pitch, pw
            else:
                x, w = x0 + (cw - pw) // 2 + k * pitch - 8, pw
            if x + w >= 0 and x <= 641:
                out.add(k)
        return out

    def _settle(self, keep_logo=False):
        """Keep the chosen title when a row refresh preserves the focus."""
        self.settle_t = anim.now()
        if not keep_logo:
            self.reset_logo()
        self._near = False

    def _back_rect(self):
        return pygame.Rect(0, 0, tokens.MODE_W, tokens.CANVAS_H if self.browse else BH)

    def band(self):
        return self._band

    def image_band(self):
        return self._move_rect() if self.item and (self.item.logo or self.item.type == "channel") else self._row_rect()

    def update(self):
        if self.root and self.loader is not None and (
                self._live_sig != self._live_sig_now()
                or (self._live_due is not None and time.time() >= self._live_due)):
            self._live_refresh()                     # a new lineup, the setting, an airing end
        dirty, band = False, None

        def add(r):
            nonlocal band
            band = r if band is None else band.union(r)
        if self.slide.active or self.scroll.active:
            dirty = True
            add(self._move_rect() if self.browse else self._row_rect())
        if self.fade_img is not None:
            dirty = True
            add(self._row_rect())
            if not self.row_fade.active:
                self.fade_img = None
        it = self.item
        cache = self.app.images
        if it:
            # preload posters for the drawn window and one beyond it; the focused size only
            # for cells on screen; backdrops for +-2
            row = self.row
            spec = None if self.browse else tokens.DETAIL_ROWS.get(it.type)
            seen = self._on_screen(row)
            for k in range(max(0, row.focus - 2), min(len(row.items), row.focus + 7)):
                p = row.items[k]
                near = k - row.focus in seen
                if spec is not None:
                    cache.prefetch(p.poster, spec["pw"], spec["ph"], tokens.GAIN["unfocused"])
                    if near:
                        cache.prefetch(p.poster, spec["fw"], spec["fh"], tokens.GAIN["art"])
                    continue
                sq = p.type in SQUARE
                cache.prefetch(p.poster, PW, PW if sq else PH, tokens.GAIN["unfocused"])
                if near or (self.browse and k == row.focus - 1):
                    w, h = HOME["poster_f"] if self.browse else (FW, FH)
                    cache.prefetch(p.poster, w, w if sq else h, tokens.GAIN["art"])
                if not self.browse and abs(k - row.focus) == 1:          # the middle size of the focus step
                    cache.prefetch(p.poster, MW, MW if sq else MH, tokens.GAIN["art"])
        if it and self.backdrop:
            # Live programme minutes can change between wall clock minute boundaries.
            if it.type == "channel":
                line = meta_line(it)
                if line != self._channel_line:
                    self._channel_line = line
                    dirty = True
                    add(self._move_rect())
            row = self.row
            # Home leaves the gradient in place when there is no backdrop.
            cover = self.browse and it.type in SQUARE and not it.art and it.poster
            ref = cover or it.art or (it.poster if not self.browse and it.type not in SQUARE else None)
            waited = anim.now() - self.settle_t
            if self.logo_due():
                dirty = True
                add(self._move_rect())
            if ref != self.back_ref and waited >= (tokens.BASE if self.browse else BACKDROP_WAIT):
                args = ((ref, shelves.FW, shelves.FW, tokens.GAIN["art"]) if cover else
                        (ref, tokens.MODE_W, BH, tokens.GAIN["backdrop"]))
                img = cache.get(*args) if ref else None
                failed = ref and self.back_ref and img is None and cache.failed_image(*args)
                if img is not None or not ref or failed:
                    self.back_old = (self.back_cur or self.empty_plate) if self.browse else self.back_cur
                    self.back_ref = ref if img is not None else None
                    self.back_cur = (draw.browse_backdrop(img, tint_only=bool(cover))
                                     if self.browse and img else img)
                    if self.back_old is not None and (self.browse or img):
                        self.back_fade.start(0, 255)
                    else:
                        self.back_fade.set(255)
                    dirty = True
                    add(self._back_rect())
            if not self._near and waited >= BACKDROP_WAIT + 4 * tokens.FIELD_MS:
                self._near = True
                for k in (row.focus - 2, row.focus - 1, row.focus + 1, row.focus + 2):
                    if 0 <= k < len(row.items):
                        q = row.items[k]
                        qref = q.art if self.browse or q.type in SQUARE else (q.art or q.poster)
                        if qref:
                            cache.prefetch(qref, 641, BH, tokens.GAIN["backdrop"])
                        if abs(k - row.focus) == 1 and q.logo and self.app.settings["title_logos"]:
                            cache.prefetch(q.logo, *tokens.LOGO)
        if self.back_fade.active:
            dirty = True
            add(self._back_rect())
        if self.late_due():
            dirty, band = True, None                 # "Loading…" after 500 ms: a full pass
        d, self.anim = self.anim, False              # set_rows, a page, a resume: full pass
        if d:
            dirty, band = True, None
        self._band = band if dirty else None
        return dirty

    def draw(self, s, focused=True):
        self.logo_layer = None
        g = self._geo()
        if self.browse:
            plate = self.back_cur or self.empty_plate
            if self.back_fade.active and self.back_old is not None:
                s.blit(self.back_old, (0, 0))
                plate.set_alpha(int(self.back_fade.value))
            s.blit(plate, (0, 0))
            plate.set_alpha(None)
        elif self.backdrop:
            if self.back_cur is not None and self.back_fade.active and self.back_old is not None:
                s.fill(C["bg"])
                s.blit(self.back_old, (0, 0))
                self.back_cur.set_alpha(int(self.back_fade.value))
                s.blit(self.back_cur, (0, 0))
                self.back_cur.set_alpha(None)
                s.blit(self.scrim, (0, 0))
            else:
                s.fill(C["bg"])
                s.blit(self._back_plate(s), (0, 0))
            s.fill(C["bg"], (0, BH, 641, 480 - BH))
        if not self.browse and not self.embedded:
            self.topbar(s, self.name, root=self.root)
        sy = self.safe["top"] + 44 + self.top_extra     # state text: the content's top left
        sw = 640 - self.safe["right"] - g["x"]
        if self.late(self.loading and not self.rows):
            draw.state(s, g["x"], sy, sw, "Loading…")
        if self.loading and not self.rows:
            return
        if self.error:
            srv = self.app.secrets.get("server_name") if hasattr(self.app, "secrets") else ""
            if "securely" in str(self.error).lower():
                draw.state(s, g["x"], sy, sw, str(self.error),
                           "Enable Secure Connections in Plex, or set allow_insecure_local in settings.json")
            else:
                head = ("Can't reach %s" % srv) if srv else "Can't reach your server"
                draw.state(s, g["x"], sy, sw, head, self.retry_line)
            return
        it = self.item
        if not it:
            draw.state(s, g["x"], sy, sw, "Nothing here yet")
            return
        if self.browse:
            shelves.paint(self, s, g, focused)
            self._hints(s)
            return
        # Title steps: with less than 40 px of room, the meta line goes and
        # the title moves down into its place.
        show_meta = g["title_bottom"] - g["title_min_top"] >= 40
        if not show_meta:
            g = dict(g, title_bottom=g["meta_y"] + 28)
        episode = self.backdrop and it.type == "episode" and it.title
        single_line = g["label_y"] - g["title_min_top"] < 28
        if single_line:
            # The library tabs and maximum margins leave one line above the posters.
            self.reset_logo()
            title = it.title if episode else it.hero_title
            draw.text(s, title + " • " + self.row.title, "label", C["text"], g["x"], g["label_y"],
                      w=sw, shadow_safe=self.safe)
        elif episode and not show_meta:
            self.reset_logo()
            # With large margins only a single line fits below the top bar.
            line = " • ".join(p for p in (ep_code(it, sep=" "), it.title, it.show_title) if p)
            draw.text(s, line, "label", C["text"], g["x"], g["title_min_top"],
                      w=min(sw, HOME["title_w"]), shadow_safe=self.safe)
        else:
            self._draw_title(s, it, g)
        if show_meta:
            mw = min(HOME["title_w"], sw)
            if it.type == "season":
                meta = shelves.information(it, mw, self.logo_layer is not None)
            else:
                meta = meta_line(it)
            if episode and (it.show_title or self.logo_layer):
                # Reserve the number and duration before fitting the episode name.
                rest = meta[len(ep_code(it)):].lstrip(" •")
                code = ep_code(it, sep=" ")
                fixed = (code + " • " if code else "") + (" • " + rest if rest else "")
                name = draw.ellipsize(fonts.style("label")[0], it.title, mw - draw.width(fixed, "label"))
                meta = " • ".join(p for p in (code, name, rest) if p)
            draw.text(s, meta, "label", C["text2"], g["x"], g["meta_y"], w=mw, shadow_safe=self.safe)
        if not single_line:
            self._draw_label(s, g)
        clip = s.get_clip()
        left, top, right, bottom = draw.safe_box(self.safe)
        s.set_clip(clip.clip((left, top, right - left, bottom - top)))
        self._draw_row(s, g)
        s.set_clip(clip)
        if self.fade_img is not None and self.row_fade.active:
            self.fade_img.set_alpha(int(self.row_fade.value))
            s.blit(self.fade_img, self._row_rect().topleft)
        self._hints(s)

    def _hints(self, s):
        if not self.embedded and self.show_hints:
            hints = [("A", "Select"), ("Y", "Search"), ("menu", "Options"), ("B", "Menu")] \
                if self.is_pad else [("A", "Select"), ("menu", "Options"), ("B", "Panel")]
            self.hintbar(s, hints)

    def _back_plate(self, s):
        """The resting backdrop with the scrim on it, in one surface of the canvas format, built
        again only when the backdrop, the scrim or the theme changes: the same pixels as
        drawing the two on the bg fill each frame (both start from that fill)."""
        from .. import theme
        key = (self.back_cur, self.scrim, theme.version, s.get_bitsize(), s.get_masks())
        plate = getattr(self, "_plate", None)
        if plate is None or plate[0] != key:
            surf = pygame.Surface((641, max(BH, self.scrim.get_height())), 0, s)
            surf.fill(C["bg"])
            if self.back_cur is not None:
                surf.blit(self.back_cur, (0, 0))
            surf.blit(self.scrim, (0, 0))
            plate = self._plate = (key, surf)
        return plate[1]

    def _draw_title(self, s, it, g):
        """The largest of: display one line, title two lines, title one line, heading one
        line, that fits the width and leaves hero_top_min under the top bar."""
        title = shelves.title_text(it)
        w = tokens.HOME["title_w"]
        room = g["title_bottom"] - g["title_min_top"]
        if self.backdrop and self.title_logo(
                s, it.logo, g["x"], g["title_min_top"], min(w, tokens.LOGO[0]), room,
                bottom=True):
            return
        if draw.width(title, "display") <= w and room >= 52:
            draw.text(s, title, "display", C["text"], g["x"], g["title_bottom"] - 52, shadow_safe=self.safe)
            return
        if room < 40:                              # the last step: heading, one line
            y = max(g["title_min_top"], g["title_bottom"] - 28)
            draw.text(s, title, "heading", C["text"], g["x"], y, w=w, shadow_safe=self.safe)
            return
        lines = draw.wrap(title, "title", w, 2 if room >= 80 else 1)
        y = g["title_bottom"] - 40 * len(lines)
        for ln in lines:
            draw.text(s, ln, "title", C["text"], g["x"], y, w=w, shadow_safe=self.safe)
            y += 40

    def _draw_label(self, s, g):
        x0, x1, y = g["x"], 640 - self.safe["right"], g["label_y"]
        if self.embedded and not self.backdrop:
            # Detail page rows zone: show cues for returning to Details and moving between rows.
            draw.text(s, self.row.title, "label", C["text"], x0, y, w=260, shadow_safe=self.safe)
            cue_x = x1
            if self.r + 1 < len(self.rows):
                nxt = self.rows[self.r + 1].title
                tw = draw.text(s, nxt, "small", C["text2"], cue_x, y + 2, w=150, align="right", shadow_safe=self.safe)
                cue_x -= tw + 8 + tokens.CUE
                draw.triangle(s, C["text2"], cue_x, y + 8, up=False)
                cue_x -= 16
            if self.r == 0:
                tw = draw.text(s, "Details", "small", C["text2"], cue_x, y + 2, align="right", shadow_safe=self.safe)
                draw.triangle(s, C["text2"], cue_x - tw - 8 - tokens.CUE, y + 8, up=True)
            else:
                prev = self.rows[self.r - 1].title
                tw = draw.text(s, prev, "small", C["text2"], cue_x, y + 2, w=140, align="right", shadow_safe=self.safe)
                draw.triangle(s, C["text2"], cue_x - tw - 8 - tokens.CUE, y + 8, up=True)
            return
        draw.text(s, self.row.title, "label", C["text"], x0, y, w=300, shadow_safe=self.safe)
        if len(self.rows) > 1 and not self.embedded:
            draw.text(s, "%d / %d" % (self.r + 1, len(self.rows)), "small", C["text2"],
                      x1, y + 2, align="right", shadow_safe=self.safe)

    def _draw_row(self, s, g):
        row = self.row
        spec = tokens.DETAIL_ROWS.get(row.items[0].type) if row.items else None
        if spec is not None:
            self._draw_cells(s, g, row, spec)
            return
        cache = self.app.images
        off = int(self.slide.value)
        sliding = off != 0
        x0 = g["x"]
        small_y = g["bottom"] - PH
        first_small_x = x0 + FW + tokens.HOME["gap"]
        for k in range(-2, 6):
            i = row.focus + k
            if not 0 <= i < len(row.items):
                continue
            it = row.items[i]
            sq = it.type in SQUARE                   # music: square art, two text lines under
            mid = None
            if k == 0 and sliding and self.slide.progress >= 0.5:
                # From half the slide the arriving poster shows at the middle
                # size, when that image is cached (it is not fetched here).
                mid = cache.get(it.poster, MW, MW if sq else MH, tokens.GAIN["art"],
                                request=False)
            if k == 0 and not sliding:
                r = pygame.Rect(x0, g["ftop"], FW, FW if sq else FH)
                img = cache.get(it.poster, r.w, r.h, tokens.GAIN["art"])
            elif mid is not None:
                r = pygame.Rect(x0 + (FW - MW) // 2 + off, g["ftop"] + FW - MW if sq else
                                g["bottom"] - MH, MW, MW if sq else MH)
                img = mid
            else:
                if k == 0:
                    x = x0 + (FW - PW) // 2
                elif k > 0:
                    x = first_small_x + (k - 1) * tokens.HOME["pitch"]
                else:
                    x = x0 + (FW - PW) // 2 + k * tokens.HOME["pitch"] - 8
                # Square art ends on the focused art's bottom line, so the text lines align.
                r = pygame.Rect(x + off, g["ftop"] + FW - PW if sq else small_y, PW, PW if sq else PH)
                img = cache.get(it.poster, r.w, r.h, tokens.GAIN["unfocused"])
            if r.right < 0 or r.left > 641:
                continue
            self._poster(s, it, r, img)
            if sq:
                foc = k == 0 and not sliding
                draw.text(s, it.title, "small", C["text"] if foc else C["text2"], r.x,
                          r.bottom + 4, w=r.w)
                sub = meta_line(it).split(" • ")[0] if it.type != "artist" else ""
                if sub:
                    draw.text(s, sub, "small", C["dim"], r.x, r.bottom + 28, w=r.w)
        cur = row.items[row.focus] if 0 <= row.focus < len(row.items) else None
        if cur is not None and cur.type in SQUARE:
            draw.focus_frame(s, (x0, g["ftop"], FW, FW))
        else:
            draw.home_frame(s, pygame.Rect(x0, g["ftop"], FW, FH))

    def _draw_cells(self, s, g, row, spec):
        """A detail page row: round people or 16:9 extras. The focused cell is
        in the left slot; art ends on one line (ftop + DETAIL_ART_END) so the name and the second
        line under each cell align."""
        cache = self.app.images
        off = int(self.slide.value)
        sliding = off != 0
        x0, pitch = g["x"], spec["pitch"]
        art_end = g["ftop"] + tokens.DETAIL_ART_END
        first_small_x = x0 + spec["fw"] + tokens.HOME["gap"]
        for k in range(-2, 6):
            i = row.focus + k
            if not 0 <= i < len(row.items):
                continue
            it = row.items[i]
            foc = k == 0 and not sliding
            if foc:
                w, h, x = spec["fw"], spec["fh"], x0
            else:
                w, h = spec["pw"], spec["ph"]
                if k == 0:
                    x = x0 + (spec["fw"] - w) // 2
                elif k > 0:
                    x = first_small_x + (k - 1) * pitch
                else:
                    x = x0 + (spec["fw"] - w) // 2 + k * pitch - 8
            r = pygame.Rect(x + (0 if foc else off), art_end - h, w, h)
            if r.right < 0 or r.left > 641:
                continue
            gain = tokens.GAIN["art" if foc else "unfocused"]
            img = cache.get(it.poster, w, h, gain)
            if spec["round"]:
                self._round_art(s, it, r, img, gain)
            else:
                draw.home_poster(s, it, r, img)
            if r.right > s.get_clip().right or r.x < x0:
                continue
            line1 = it.title
            line2 = meta_line(it)
            draw.text(s, line1, "small", C["text"] if foc else C["text2"], r.x, art_end + 4,
                      w=max(w, pitch - tokens.HOME["gap"]))
            if line2:
                draw.text(s, line2, "small", C["dim"], r.x, art_end + 28,
                          w=max(w, pitch - tokens.HOME["gap"]))
        fr = pygame.Rect(x0, art_end - spec["fh"], spec["fw"], spec["fh"])
        if spec["round"]:
            pygame.draw.circle(s, C["focus"], fr.center, spec["fw"] // 2, tokens.FOCUS_OUTLINE)
        else:
            draw.home_frame(s, fr)

    def _round_art(self, s, it, r, img, gain):
        """A round person photo, cut on the UI thread and kept per (ref, size, gain); no photo:
        a track disc with the initials."""
        d = r.w
        if img is not None:
            key = (it.poster, d, round(gain, 2))
            cut = self._round.get(key)
            if cut is None:
                from .. import avatars
                cut = self._round[key] = avatars.round_surface(img, d)
            s.blit(cut, r.topleft)
            return
        pygame.draw.circle(s, C["track"], r.center, d // 2)
        ini = "".join(w[0] for w in it.title.split()[:2]).upper()
        draw.text(s, ini, "heading", C["text2"], r.x, r.centery - 14, w=d, align="center")

    def _poster(self, s, it, r, img):
        if it.type == "channel":
            dur = it.duration_ms or 1
            it.view_offset_ms = int(max(0, min(dur, dur - (it.extra["end"] - time.time()) * 1000)))
        draw.home_poster(s, it, r, img)

    def _prepare_background(self):
        if self.browse:
            self.empty_plate = draw.browse_backdrop(None)
        else:
            self.scrim = draw.home_scrim() if self.backdrop else None

    def theme_changed(self):
        """A theme or High Contrast change: the scrim is in bg, and the backdrop
        was cut at the old gain; it loads again at the new one."""
        self._prepare_background()
        self.back_old, self.back_cur, self.back_ref = None, None, None
        self.back_fade.set(255)
