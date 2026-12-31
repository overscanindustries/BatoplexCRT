"""Title, playback actions and the first row of related content."""
import pygame

from .. import anim, draw, inputs, tokens
from ..model import Row
from ..tokens import C, DETAIL
from ..overlay import icon
from . import Overlay, Screen, ep_code, fmt_clock, meta_line, poster_gain, shelves

ROW_ORDER = ("cast", "extras", "related")          # stock Plex order; an empty row is left out
ROW_TITLES = {"cast": "Cast & Crew", "extras": "Extras", "related": "More Like This"}
# A button that went away gives the focus to the one that took its place.
FOCUS_ALT = {"resume": "play", "restart": "play", "play": "resume", "watch": "unwatch",
             "unwatch": "watch", "watchlist": "watch"}


class DetailScreen(Screen):
    def __init__(self, app, item):
        super().__init__(app)
        self.item = item
        self.name = {"movie": "Movie", "show": "Show"}.get(item.type, "Episode")
        self.focus = 0
        self.fkey = None                 # the focused button's key
        self.full = item
        self.zone = "top"                # "top" | "rows"
        self.parts = {}                  # row key -> items (kept for a return to the page)
        self.home = None                 # the embedded rows view
        self.zfade = anim.Anim(tokens.ROW_FADE, anim.LINEAR)   # zone change: a crossfade cut
        self.zfade_img = None
        self._band = None
        # The provider and the sources generation are taken now; a reply that comes
        # back after a profile or server change is dropped before it starts other calls.
        self.prov = app.provider_for(item)
        self.gen = app.src_gen
        self.filter_gen = 0
        self._rows_started = False
        prov = self.prov
        self._bg(lambda: prov.details(item), self._loaded, lambda e: self._start_rows())

    def _bg(self, fn, done, fail=None):
        gen = self.gen
        filter_gen = self.filter_gen

        def ok(r):
            if self.app.src_gen == gen and filter_gen == self.filter_gen:
                done(r)

        def bad(e):
            if fail is not None and self.app.src_gen == gen and filter_gen == self.filter_gen:
                fail(e)
        self.run_bg(fn, ok, bad)         # a failure is logged (run_bg); its row does not show

    def _loaded(self, full):
        if full is not None:
            self.full = full
            if self.item.logo and not full.logo:
                self.full.logo = self.item.logo
        self._set_part("cast", self.full.extra.get("people") or [])
        self._start_rows()
        self.anim = True

    def browse_filter_changed(self):
        if self.item.type in ("movie", "show"):
            self.filter_gen += 1
            self._rows_started = False
            self._set_part("related", [])
            self._start_rows()
            self._reload()

    def _reload(self):
        """A show after a played episode or a mark: On Deck and the counts again; the
        rows and the focus stay."""
        prov, item = self.prov, self.item
        self._bg(lambda: prov.details(item), self._loaded)

    def _start_rows(self):
        """Extras and More Like This load on their own workers, once; each row
        shows when it lands. An episode makes no related call."""
        if self._rows_started:
            return
        self._rows_started = True
        prov, it = self.prov, self.item
        if hasattr(prov, "extras"):
            self._bg(lambda: prov.extras(it), lambda r: self._set_part("extras", r))
        if hasattr(prov, "related") and it.type in ("movie", "show"):
            self._bg(lambda: prov.related(it), lambda r: self._set_part("related", r))

    def _set_part(self, key, items):
        """A row landed. Rows have stable keys; the current row and each row's focus stay,
        whatever order the replies come back in."""
        self.parts[key] = list(items)
        rows = [Row(k, ROW_TITLES[k], list(self.parts[k])) for k in ROW_ORDER if self.parts.get(k)]
        if self.home is None:
            from .home import HomeScreen
            self.home = HomeScreen(self.app, title=self.full.hero_title, rows=rows,
                                   embedded=True, root=False, backdrop=False)
        else:
            self.home.set_rows(rows, keep_focus=True)
        if self.zone == "rows" and not self.home.rows:
            self.zone = "top"
        self.anim = True

    @property
    def has_rows(self):
        return self.home is not None and bool(self.home.rows)

    # ------------------------------------------------------------ buttons
    def buttons(self):
        """The primary action and the available shortcuts in controller order."""
        it = self.full
        b = []
        if it.type == "show":
            od = it.extra.get("on_deck")         # play is the On Deck episode
            if od is not None:
                b.append(("play", "play", " ".join(x for x in (
                    "Resume" if od.view_offset_ms and not od.watched else "Play",
                    ep_code(od, " ")) if x)))
            b.append(("episodes", "episodes", "Episodes"))
        elif it.view_offset_ms and not it.watched:
            b.append(("resume", "play", "Resume from " + fmt_clock(it.view_offset_ms)))
            b.append(("restart", "restart", "Play from Start"))
        else:
            b.append(("play", "play", "Play"))
        from .actions import can_watch               # before Mark as Played
        if can_watch(self.app, it):
            on = self.app.watchlist.item_state(it)
            b.append(("watchlist", "bookmark_on" if on else "bookmark",
                      "Remove from Watchlist" if on else "Add to Watchlist"))
        if self.trailer() is not None:
            b.append(("trailer", "trailer", "Play Trailer"))
        if it.watched:
            b.append(("unwatch", "uncheck", "Mark as Unplayed"))
        else:
            b.append(("watch", "check", "Mark as Played"))
        if self.more_items():
            b.append(("more", "more", "More"))
        return b

    def _focus_index(self, btns):
        keys = [k for k, _i, _l in btns]
        k = self.fkey
        if k in keys:
            return keys.index(k)
        if FOCUS_ALT.get(k) in keys:
            return keys.index(FOCUS_ALT[k])
        return min(self.focus, len(keys) - 1)

    def _sync_focus(self, btns):
        """The key is kept only once the user moved or pressed: before that the first button
        has the focus, also when Play arrives late (a show's On Deck)."""
        self.focus = self._focus_index(btns) if self.fkey is not None else 0

    def apply_files(self, files, exact=False, reload=True):
        for f in files:
            if f["item_id"] == self.full.id and f.get("server_id") in (None, self.full.server_id):
                self.full.view_offset_ms = f["position_ms"]
                self.full.watched = f["watched"] if exact else (f["watched"] or self.full.watched)
        if self.home is not None:            # the rows below show marks too
            self.home.apply_files(files, exact, reload=False)
        if files and reload and self.full.type == "show":
            self._reload()                   # an episode played or the show was marked
        self.anim = True

    def theme_ref(self):
        return self.full.theme if self.full.type in ("episode", "show") else None

    def theme_changed(self):
        if self.home is not None:
            self.home.theme_changed()

    def focus_identity(self):
        if self.zone == "rows" and self.home is not None:
            return self.home.focus_identity()
        btns = self.buttons()
        self._sync_focus(btns)
        return ("btn", btns[self.focus][0]) if btns else super().focus_identity()

    @property
    def menu_title(self):
        if self.zone == "rows" and self.home is not None:
            return self.home.menu_title
        return self.full.hero_title

    @property
    def menu_ok(self):
        if self.zone == "top":
            return True
        if self.zone == "rows" and self.home is not None:
            it = self.home.item
            return it is not None and it.type != "person"
        return False

    def more_items(self, watch=False):
        """More (…): what the row does not show (Plex More menu). watch: the
        Watchlist row too (the Start menu; the More button leaves it to its button)."""
        it = self.full
        rows = []
        if it.type == "episode" and it.show_id:
            rows.append(("Go to Show", lambda: self.app.go_to_show(it)))
        trailer = self.trailer()
        if trailer is not None:
            rows.append(("Play Trailer", lambda: self.app.play(trailer, resume=False)))
        if getattr(self, "_summary_cut", False):
            rows.append(("Full Summary", self._show_summary))
        from .actions import item_rows
        return rows + item_rows(self, it, watch=watch)

    def _show_summary(self):
        self.app.overlay(SummaryOverlay(self.app, self, self.full.hero_title, self.full.summary))

    def menu_items(self):
        if self.zone == "rows" and self.home is not None:
            return self.home.menu_items()
        it = self.full
        rows = []
        if it.view_offset_ms and not it.watched:
            rows.append(("Play from Start", lambda: self.app.play(it, resume=False)))
        rows.append(("Mark as Unplayed" if it.watched else "Mark as Played",
                     lambda: self._mark(not it.watched)))
        return rows + self.more_items(watch=True)

    def trailer(self):
        if self.full.type != "movie":
            return None
        return next((c for c in self.parts.get("extras") or []
                     if c.extra.get("subtype") == "trailer"), None)

    def _mark(self, watched):
        if self.full.type == "show":
            from .system import ConfirmDialog
            verb = "Mark Played" if watched else "Mark Unplayed"
            q = "Mark %s as %s?" % (self.full.title, "played" if watched else "unplayed")
            def do():
                self.app.mark_watched(self.full, watched)
                self.anim = True
            self.app.overlay(ConfirmDialog(self.app, self, q, verb, do))
            return
        self.app.mark_watched(self.full, watched)
        self.anim = True

    # ------------------------------------------------------------ input
    def _set_zone(self, z):
        canvas = getattr(self.app, "canvas", None)
        if canvas is not None:
            self.zfade_img = canvas.copy()
            self.zfade.start(255, 0)
        self.zone = z
        self.anim = True

    def handle(self, a):
        self.anim = True
        if self.zone == "rows":
            if a == inputs.BACK:
                self.app.pop()
            elif a == inputs.UP and self.home.r == 0:
                self._set_zone("top")
            elif a == inputs.OK:
                it = self.home.item
                if it is not None:
                    self.app.open_item(it)     # a person page, a title's page
            elif a in (inputs.LEFT, inputs.RIGHT, inputs.UP, inputs.DOWN):
                self.home.handle(a)
            return
        btns = self.buttons()
        self._sync_focus(btns)
        if a == inputs.BACK:
            self.app.pop()
        elif a == inputs.DOWN:
            if self.has_rows:
                self._set_zone("rows")
        elif a == inputs.LEFT and self.focus > 0:
            self.focus -= 1
        elif a == inputs.RIGHT and self.focus < len(btns) - 1:
            self.focus += 1
        elif a == inputs.Y:
            self._mark(not self.full.watched)
        elif a == inputs.OK:
            key = btns[self.focus][0]
            if key == "play" and self.full.type == "show":
                self.app.play(self.full.extra["on_deck"], resume=True)
            elif key == "episodes":
                from .episodes import EpisodeScreen
                self.app.push(EpisodeScreen(self.app, self.full.id, self.full.title,
                                            show=self.full))
            elif key in ("resume", "play"):
                self.app.play(self.full, resume=True)
            elif key == "trailer":
                self.app.play(self.trailer(), resume=False)
            elif key == "restart":
                self.app.play(self.full, resume=False)
            elif key in ("watch", "unwatch"):
                self._mark(key == "watch")
            elif key == "watchlist":
                self.app.watchlist.set(self.full, not self.app.watchlist.item_state(self.full))
            elif key == "more":
                from .actions import ordered
                self.app.open_menu(ordered(self.more_items()), settings=False)
        self.fkey = btns[self.focus][0]

    def on_resume(self, result=None):
        files = (result or {}).get("files") or []
        for f in files:
            if f["item_id"] == self.full.id and f.get("server_id") in (None, self.full.server_id):
                self.full.view_offset_ms = f["position_ms"]
                self.full.watched = f["watched"] or self.full.watched
        if files and self.home is not None:
            self.home.apply_files(files, reload=False)
        self.anim = True

    # ------------------------------------------------------------ update/draw
    def update(self):
        d, self.anim = self.anim, False
        band = None
        if self.zfade_img is not None:
            d = True
            if not self.zfade.active:
                self.zfade_img = None
        elif self.zone == "rows" and self.home is not None and self.home.update():
            band = self.home.band()                    # the row slide: its band only
            if not d:
                self._band = band
                return True
        self._band = None
        wv = getattr(getattr(self.app, "watchlist", None), "version", None)
        if wv != getattr(self, "_wv", None):         # the Watchlist button state changed
            self._wv, d = wv, True
        return d or (self.zone == "top" and self.logo_due()) or self.app.images.version != getattr(self, "_iv", -1)

    def band(self):
        return self._band

    def image_band(self):
        if self.zone == "rows" and self.home is not None and self.zfade_img is None \
                and getattr(self, "_back_shown", False):   # a late backdrop: full pass
            return self.home.image_band()
        return None

    def draw(self, s):
        self._iv = self.app.images.version
        self.logo_layer = None
        it = self.full
        back = self.app.images.get(it.art or self.item.art, tokens.MODE_W, tokens.BACKDROP[1],
                                   tokens.GAIN["backdrop_detail"])
        self._back_shown = back is not None
        self.artwork(s, back)
        if self.zone == "rows" and self.home is not None:
            draw.rect(s, C["bg"], s.get_rect(), alpha=tokens.SCRIM // 2)
            self.topbar(s, self.full.hero_title)
            self.home.draw(s)
        else:
            self._draw_top(s)
        if self.zfade_img is not None and self.zfade.active:
            self.zfade_img.set_alpha(int(self.zfade.value))
            s.blit(self.zfade_img, (0, 0))
            self.zfade_img.set_alpha(None)
        if self.show_hints:
            hints = [("A", "Select"), ("Y", "Played"), ("menu", "Options"), ("B", "Back")] \
                if self.is_pad else [("A", "Select"), ("menu", "Options"), ("B", "Back")]
            self.hintbar(s, hints)

    def _draw_top(self, s):
        it = self.full
        x, top, right, bottom = draw.safe_box(self.safe)
        if self.show_hints:
            bottom -= tokens.HOME["hint_space"]
        w = right - x
        y = top + tokens.HOME["title_height"]
        shelves.title(self, s, it, dict(x=x, right=right, title_min_top=top, title_bottom=y))
        if it.type == "episode":
            draw.text(s, it.title, "heading", C["text"], x, y + 4, w=w, shadow_safe=self.safe)
            y += tokens.TYPE["heading"][2] + 4
        meta = meta_line(it) if it.type == "episode" else shelves.information(it, w, False)
        y += tokens.SPACE[1]
        tw = draw.text(s, meta, "small", C["text2"], x, y, w=w, shadow_safe=self.safe)
        start = x + tw + (tokens.INSET if tw else 0)
        draw_badges(s, it.ratings[:2], start, y, right - start)
        y += tokens.TYPE["small"][2] + tokens.INSET
        actions_y = y
        y += tokens.CTRL_H + tokens.INSET
        # Reserve the same summary space while the server returns related rows.
        line = tokens.TYPE["body"][2]
        n = min(3, max(1, (bottom - y - tokens.HEAD_H - tokens.INSET) // line))
        sw = min(w, DETAIL["summary_w"])
        self._summary_cut = len(draw.wrap(it.summary, "body", sw, n + 1)) > n
        self._actions(s, x, actions_y, w)
        for i, text in enumerate(draw.wrap(it.summary, "body", sw, n)):
            draw.text(s, text, "body", C["text2"], x, y + i * line, w=sw, shadow_safe=self.safe)
        if self.has_rows:
            y += (n * line if it.summary else 0) + tokens.SPACE[4]
            self._preview(s, x, y, right, bottom)

    def _actions(self, s, x, y, w):
        btns = self.buttons()
        self._sync_focus(btns)
        bx = x
        h = tokens.CTRL_H
        for i, (key, ic, label) in enumerate(btns):
            selected = self.focus == i
            col = C["ink"] if selected else C["text"]
            fill = C["focus"] if selected else C["raised"]
            if not i:
                # Keep the primary action legible while another control has focus.
                bw = DETAIL["action"]
                draw.rounded(s, fill, (bx, y, bw, h))
                name = "Resume" if key == "resume" else label.split(" ")[0]
                tx = bx + (bw - draw.width(name, "label") - 28) // 2
                icon(s, ic, tx, y + 8, col)
                draw.text(s, name, "label", col, tx + 28, y + 8, w=bx + bw - tx - 28)
                if self.full.progress:
                    draw.progress(s, bx, y + h + 4, bw, self.full.progress)
            else:
                bw = h
                pygame.draw.circle(s, fill, (bx + h // 2, y + h // 2), h // 2)
                icon(s, ic, bx + 8, y + 8, col)
            bx += bw + tokens.BTN_GAP
        key, _, label = btns[self.focus]
        if self.focus or self.full.type == "show" and key == "play":
            if not self.focus:
                label = ep_code(self.full.extra["on_deck"], " ")
            room = x + w - bx
            lines = draw.wrap(label, "small", room, 2)
            line_h = tokens.TYPE["small"][2]
            top = y + (h - len(lines) * line_h) // 2
            for i, line in enumerate(lines):
                draw.text(s, line, "small", C["text"], bx, top + i * line_h, w=room, shadow_safe=self.safe)


    def _preview(self, s, x, y, right, bottom):
        row = self.home.rows[0]
        if y + tokens.TYPE["home_row"][2] > bottom:
            return
        draw.text(s, row.title, "home_row", C["text"], x, y, w=right - x)
        y += tokens.HEAD_H
        if bottom - y < tokens.HOME["min_preview"]:
            draw.triangle(s, C["text2"], right - tokens.CUE - 2, y - 28)
            return
        clip = s.get_clip()
        s.set_clip(clip.clip((x, y, right - x, bottom - y)))
        spec = tokens.DETAIL_ROWS.get(row.items[0].type)
        w, h = (spec["pw"], spec["ph"]) if spec else tokens.HOME["poster"]
        if spec and spec["round"]:
            w = h = min(w, tokens.DETAIL["portrait"])
        for item in row.items[row.focus:row.focus + 6]:
            r = pygame.Rect(x, y, w, h)
            gain = poster_gain(item)
            img = self.app.images.get(item.poster, w, h, gain)
            if spec and spec["round"]:
                self.home._round_art(s, item, r, img, gain)
            else:
                draw.home_poster(s, item, r, img)
            x += w + tokens.HOME["gap"]
            if x >= right:
                break
        s.set_clip(clip)


BADGE_H, BADGE_MARK, BADGE_GAP = 24, 20, 16


def badge_width(r):
    """One badge: the 20 px mark (or the source tag box), 8 px, the value."""
    if r.source in ("imdb", "tmdb"):
        mark = draw.width(r.source.upper(), "tag") + 12
    else:
        mark = BADGE_MARK
    return mark + 8 + draw.width(r.value, "label")


def badges_fit(ratings, w):
    """How many badges fit in w, in order (the last ones drop)."""
    n, x = 0, 0
    for r in ratings:
        bw = badge_width(r)
        if x + bw > w:
            break
        x += bw + BADGE_GAP
        n += 1
    return n


def draw_badges(s, ratings, x, y, w, raised=None):
    """Generic marks (no logos, no trademarks), fill against outline for the
    state. y: the top of the 24 px line; the mark is 20 px at y+2."""
    for r in ratings[:badges_fit(ratings, w)]:
        my = y + 2
        if r.source in ("imdb", "tmdb"):
            tag = r.source.upper()
            mw = draw.width(tag, "tag") + 12
            draw.rect(s, raised or C["raised"], (x, my, mw, BADGE_MARK))
            draw.text(s, tag, "tag", C["text2"], x + 6, my)
        else:
            mw = BADGE_MARK
            _mark(s, r, x, my)
        draw.text(s, r.value, "label", C["text"], x + mw + 8, y)
        x += badge_width(r) + BADGE_GAP


def _mark(s, r, x, y):
    m = BADGE_MARK
    cx, cy = x + m // 2, y + m // 2
    if r.source == "rt" and r.kind == "audience":
        if r.state == "down":
            # Tipped-over bucket silhouette so spilled vs. upright differs in shape, not just color.
            cup_down = [(x + 2, y + 3), (x + 2, y + m - 3), (x + m - 2, y + m - 6),
                        (x + m - 2, y + 6)]
            pygame.draw.polygon(s, C["dim"], cup_down, 2)
        else:
            cup = [(x + 1, y + 2), (x + m - 1, y + 2), (x + m - 5, y + m - 2), (x + 5, y + m - 2)]
            pygame.draw.polygon(s, C["accent"], cup)
    elif r.source == "rt":
        if r.state == "rotten":
            pygame.draw.circle(s, C["ok"], (cx, cy), m // 2 - 1, 2)
            pygame.draw.line(s, C["ok"], (x + 4, y + m - 4), (x + m - 4, y + 4), 3)
        else:
            pygame.draw.circle(s, C["error"], (cx, cy), m // 2)
    else:
        import math
        pts = []
        for k in range(10):
            rad = (m // 2) if k % 2 == 0 else (m // 5)
            a = math.pi / 2 + k * math.pi / 5
            pts.append((cx + rad * math.cos(a), cy - rad * math.sin(a)))
        pygame.draw.polygon(s, C["accent"], pts)


class SummaryOverlay(Overlay):
    """Full title summary in body text inside a raised panel; scrolls if longer than the box."""
    name = "SUMMARY"
    LINE_H = 26

    def __init__(self, app, under, title, text):
        super().__init__(app, under)
        self.title = title or ""
        self.text = text or ""
        self.top = 0

    def _layout(self):
        x0, y0, x1, y1 = draw.safe_box(self.safe)
        pad = tokens.DIALOG_PAD
        w = min(480, x1 - x0)
        footer = 16 + 24 if self.show_hints else 0
        avail = max(self.LINE_H, (y1 - y0) - 2 * pad - 28 - 12 - footer)
        fit = max(1, avail // self.LINE_H)
        tw = max(40, w - 2 * pad)
        lines = draw.wrap(self.text, "body", tw, 200) or [""]
        scrollable = len(lines) > fit
        if scrollable:
            tw = max(40, w - 2 * pad - 12)
            lines = draw.wrap(self.text, "body", tw, 200) or [""]
        vis = min(len(lines), fit)
        h = min(y1 - y0, draw.even(2 * pad + 28 + 12 + vis * self.LINE_H + footer))
        x = x0 + (x1 - x0 - w) // 2
        y = max(y0, (y0 + (y1 - y0 - h) // 2) // 4 * 4)
        return x, y, w, h, lines, fit, scrollable

    def handle(self, a):
        _x, _y, _w, _h, lines, fit, _scr = self._layout()
        max_top = max(0, len(lines) - fit)
        if a == inputs.UP:
            self.top = max(0, self.top - 1)
        elif a == inputs.DOWN:
            self.top = min(max_top, self.top + 1)
        elif a in (inputs.LB, inputs.LT):
            self.top = max(0, self.top - fit)
        elif a in (inputs.RB, inputs.RT):
            self.top = min(max_top, self.top + fit)
        elif a in (inputs.BACK, inputs.OK):
            self.app.pop()
        elif a == inputs.QUIT:
            self.app.quit()

    def draw(self, s):
        self.draw_under(s)
        x, y, w, h, lines, fit, scrollable = self._layout()
        pad = tokens.DIALOG_PAD
        draw.panel_fill(s, (x, y, w, h))
        draw.text(s, self.title, "heading", C["text"], x + pad, y + pad, w=w - 2 * pad)
        ty = y + pad + 40
        tw = w - 2 * pad - (12 if scrollable else 0)
        self.top = max(0, min(self.top, max(0, len(lines) - fit)))
        for ln in lines[self.top:self.top + fit]:
            draw.text(s, ln, "body", C["text2"], x + pad, ty, w=tw)
            ty += self.LINE_H
        if scrollable:
            sh = fit * self.LINE_H
            draw.scrollbar(s, x + w - pad - tokens.SCROLLBAR_W, y + pad + 40, sh,
                           self.top, fit, len(lines))
        hints = [("updown", "Scroll"), ("B", "Close")] if scrollable else [("B", "Close")]
        self.hintbar(s, hints, bounds=(x + pad, y + h - pad - 24, w - 2 * pad))
