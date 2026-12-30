"""Screen Saver settings, live previews, type selection and customization."""
import json

import pygame

from .. import draw, inputs, saveropts
from ..tokens import C
from . import Screen, listlayout

START = [(0, "Off"), (1, "1 Minute"), (3, "3 Minutes"), (5, "5 Minutes"),
         (10, "10 Minutes"), (15, "15 Minutes"), (30, "30 Minutes")]
GAP = 24
FRAME = 2


def value_label(choices, v):
    return dict(choices).get(v, str(v))


def step(choices, cur, a):
    """The next value for Left / Right (clamped) or A (wraps)."""
    vals = [c[0] for c in choices]
    i = vals.index(cur) if cur in vals else 0
    if a == inputs.LEFT:
        i = max(0, i - 1)
    elif a == inputs.RIGHT:
        i = min(len(vals) - 1, i + 1)
    else:
        i = (i + 1) % len(vals)
    return vals[i]


class PreviewBox:
    """A live saver of one type and its current options, scaled into a 4:3 box."""

    def __init__(self, app):
        self.app = app
        self.sv = None
        self.key = None
        self.canvas = None
        self.img = None
        self.dirty = False
        self.allow_fetch = False

    def show(self, kind):
        """Make the saver again when the type or an option changed."""
        key = (kind, json.dumps(saveropts.all_of(self.app.settings, kind), sort_keys=True,
                                default=str))
        if key == self.key:
            return
        self.close()
        from ..saver import Screensaver
        self.key = key
        self.img = None                           # no picture of the old type for a field
        self.sv = Screensaver(self.app, kind=kind, music=False, inset=True)
        if self.allow_fetch:
            self.allow_fetch = False
            if getattr(self.sv, "impl", None) is not None:
                self.sv.impl.allow_inset_fetch = True
        self.sv.held = True
        self.dirty = True

    def close(self):
        if self.sv is not None:
            self.sv.held = False
        self.sv, self.key = None, None

    def update(self, size):
        """Once a field. True when the box picture changed. Nothing while a real saver
        shows (Preview): the page is under it."""
        if self.sv is None or getattr(self.app, "saver", None) is not None:
            return False
        changed = self.sv.update() or self.dirty
        if changed or self.img is None or self.img.get_size() != size:
            if self.canvas is None:
                self.canvas = draw.opaque_surface((641, 480))
            self.sv.draw(self.canvas)
            self.img = pygame.transform.smoothscale(self.canvas, size)
            self.dirty = False
            return True
        return False

    def draw(self, s, rect):
        r = pygame.Rect(rect)
        draw.rect(s, C["track"], r.inflate(2 * FRAME, 2 * FRAME))
        if self.img is not None and self.img.get_size() == r.size:
            s.blit(self.img, r.topleft)
        else:
            s.fill((0, 0, 0), r)


def box_rect(scr, list_w):
    """The 4:3 preview box right of a list of width list_w, at the list top."""
    x, full, y0, y1 = listlayout.area(scr)
    w = full - list_w - GAP - 2 * FRAME
    w -= w % 4
    h = (w * 3 // 4) // 4 * 4
    return pygame.Rect(x + list_w + GAP + FRAME, y0 + FRAME, w, h)


class _SaverPage(Screen):
    has_help_line = True
    LIST_W = 320

    def __init__(self, app):
        super().__init__(app)
        self.focus = 0
        self.top = 0
        self.box = PreviewBox(app)

    def handle(self, a):
        rows = self.rows()
        self.focus = min(self.focus, len(rows) - 1)
        st = self.app.settings
        if a == inputs.BACK:
            self.box.close()
            self.app.saved(st.save())
            self.app.pop()
            return
        if a in (inputs.UP, inputs.DOWN):
            self.focus = max(0, min(len(rows) - 1, self.focus + (1 if a == inputs.DOWN else -1)))
            x, _w, y0, y1 = listlayout.area(self, self.LIST_W)
            self._press = pygame.Rect(0, y0 - 4, x + self.LIST_W + 8, y1 - y0 + 8)
            # The help line under the list changes too (full width)
            self._press.union_ip(pygame.Rect(0, 480 - self.safe["bottom"] - 28, 641, 32))
            return
        if a not in (inputs.OK, inputs.LEFT, inputs.RIGHT):
            return
        key = rows[self.focus][1]
        if key == "min":
            st["screensaver_min"] = step(START, st["screensaver_min"], a)
        elif key == "type":
            if a == inputs.OK:
                self.box.close()
                self.app.push(TypeScreen(self.app))
                return
            types = [(k, saveropts.label(k)) for k in saveropts.SAVERS]
            st["screensaver_type"] = step(types, self.kind, a)
        elif key.startswith("opt:"):
            opt = saveropts.option(self.kind, key[4:])
            current = saveropts.get(st, self.kind, opt[0])
            if key == "opt:style":
                current = saveropts.aquarium_style(st)
                if current == "custom":
                    current = "classic"
            saveropts.put(st, self.kind, opt[0], step(opt[2], current, a))
        else:
            if a == inputs.OK:
                if key == "preview":
                    self.app.saved(st.save())
                    self.box.close()
                    self.app.start_saver(self.kind, preview=True)
                else:
                    self.open_action(key)
            return
        self.app.saved(st.save())
        self.focus = min(self.focus, len(self.rows()) - 1)

    def on_resume(self, result=None):
        self.focus = min(self.focus, len(self.rows()) - 1)

    def update(self):
        self.box.show(self.kind)
        return self.box.update(box_rect(self, self.LIST_W).size)

    def band(self):
        return box_rect(self, self.LIST_W).inflate(2 * FRAME + 2, 2 * FRAME + 2)

    def draw(self, s):
        draw.background(s)
        self.topbar(s, self.title)
        rows = self.rows()
        listlayout.draw_list(self, s, rows, self.focus, width=self.LIST_W)
        r = listlayout.items(rows)[min(self.focus, len(rows) - 1)] if rows else None
        if r is not None and not getattr(self, "hide_hints", False):
            sf = self.safe
            draw.text(s, saveropts.help_for(self.kind, r[1]), "small", C["text2"], sf["left"],
                      480 - sf["bottom"] - 24, w=640 - sf["left"] - sf["right"])
        self.box.show(self.kind)
        if self.box.img is None:
            self.box.update(box_rect(self, self.LIST_W).size)
        self.box.draw(s, box_rect(self, self.LIST_W))


class SaverScreen(_SaverPage):
    name = "SCREEN SAVER"
    title = "Screen Saver"

    def open_action(self, key):
        if key == "customize":
            self.box.close()
            self.app.push(CustomizeScreen(self.app, self.kind))

    @property
    def kind(self):
        return self.app.settings["screensaver_type"]

    def rows(self):
        st = self.app.settings
        kind = self.kind
        out = [("action", "type", "Type", draw.with_chevron(saveropts.label(kind))),
               ("choice", "min", "Start After", value_label(START, st["screensaver_min"]))]
        if kind not in saveropts.NO_MUSIC_ROW:
            out.append(("choice", "opt:music", "During Music",
                        value_label(saveropts.MUSIC[2], saveropts.get(st, kind, "music"))))
        if kind == "flying":
            o = saveropts.option(kind, "objects")
            out.append(("choice", "opt:objects", o[1],
                        value_label(o[2], saveropts.get(st, kind, "objects"))))
        elif saveropts.customize_options(kind):
            out.append(("action", "customize", "Customize", draw.CHEVRON))
        out.append(("action", "preview", "Preview Full Screen", ""))
        return out


class TypeScreen(Screen):
    """The types as rows, a live preview of the focused one. A keeps it, B goes back."""
    name = "SCREEN SAVER TYPE"
    LIST_W = 220

    def __init__(self, app):
        super().__init__(app)
        self.keys = list(saveropts.SAVERS)
        cur = app.settings["screensaver_type"]
        self.focus = self.keys.index(cur) if cur in self.keys else 0
        self.top = 0
        self.box = PreviewBox(app)

    def handle(self, a):
        if a in (inputs.UP, inputs.DOWN):
            self.focus = max(0, min(len(self.keys) - 1,
                                    self.focus + (1 if a == inputs.DOWN else -1)))
        elif a == inputs.OK:
            st = self.app.settings
            st["screensaver_type"] = self.keys[self.focus]
            self.app.saved(st.save())
            self.box.close()
            self.app.pop()
        elif a == inputs.BACK:
            self.box.close()
            self.app.pop()

    def update(self):
        self.box.show(self.keys[self.focus])
        return self.box.update(box_rect(self, self.LIST_W).size)

    def band(self):
        return box_rect(self, self.LIST_W).inflate(2 * FRAME + 2, 2 * FRAME + 2)

    def draw(self, s):
        draw.background(s)
        self.topbar(s, "Screen Saver Type")
        cur = self.app.settings["screensaver_type"]
        rows = [("type", k, saveropts.label(k), "") for k in self.keys]
        listlayout.draw_list(self, s, rows, self.focus, width=self.LIST_W,
                             current=lambda r: r[1] == cur)
        self.box.show(self.keys[self.focus])
        if self.box.img is None:
            self.box.update(box_rect(self, self.LIST_W).size)
        self.box.draw(s, box_rect(self, self.LIST_W))
        self.hintbar(s, [("A", "Select"), ("B", "Cancel")])


class CustomizeScreen(_SaverPage):
    """Settings for one saver type, with a live preview beside the rows."""
    name = "SCREEN SAVER OPTIONS"

    def __init__(self, app, kind):
        super().__init__(app)
        self.kind = kind
        self.title = saveropts.label(kind)
        self.geocoding = False
        self._geo_gen = 0

    def open_action(self, key):
        if key == "where":
            self._ask_place()
        elif key == "playlist":
            self._pick_playlist()
        elif key == "set":
            self.app.push(shuffle_set_screen(self.app))
        elif key == "restore":
            self._confirm_restore()

    def rows(self):
        st, kind = self.app.settings, self.kind
        out = []
        for key, label, choices, _default, _when in saveropts.visible(st, kind):
            value = saveropts.aquarium_style(st) if kind == "aquarium" and key == "style" else \
                    saveropts.get(st, kind, key)
            shown = "Custom" if kind == "aquarium" and value == "custom" else \
                    value_label(choices, value)
            out.append(("choice", "opt:" + key, label, shown))
            if kind == "weather" and key == "place" and value == "custom":
                where = saveropts.extra(st, kind, "where") or {}
                lbl = "Searching…" if self.geocoding else (where.get("name") or "Not Set")
                out.append(("action", "where", "City or ZIP", draw.with_chevron(lbl)))
        if kind == "weather":
            pl = saveropts.extra(st, kind, "playlist") or {}
            out.append(("action", "playlist", "Music Playlist",
                        draw.with_chevron(pl.get("title") or "None")))
        if kind == "shuffle":
            n = len(saveropts.shuffle_set(st))
            out.append(("action", "set", "Screen Savers",
                        draw.with_chevron("%d Selected" % n)))
        out.append(("action", "preview", "Preview Full Screen", ""))
        if kind == "aquarium":
            out.append(("action", "restore", "Restore Defaults", ""))
        return out

    def _ask_place(self):
        from .name import NameScreen
        st = self.app.settings
        cur = (saveropts.extra(st, "weather", "where") or {}).get("typed", "")
        self.app.push(NameScreen(self.app, cur, "Save", self._geocode,
                                 placeholder="ZIP or city", max_len=40, title="Weather Location"))

    def _geocode(self, typed):
        from .. import weather
        typed = (typed or "").strip()
        if not typed:
            return
        self._geo_gen += 1
        gen = self._geo_gen
        self.geocoding = True
        country = (weather.load_cache().get("geoip") or {}).get("country")

        def done(found):
            if gen != self._geo_gen:
                return
            self.geocoding = False
            if self not in self.app.stack:
                return
            if not found:
                self.app.toast("Can't find %s" % typed)
            elif len(found) == 1:
                self._set_place(found[0], typed)
            else:
                rows = [(", ".join(p for p in (f["name"], f["region"], f["country"]) if p),
                         lambda f=f: self._set_place(f, typed)) for f in found]
                from .menu import MenuScreen
                self.app.push(MenuScreen(self.app, self, "Choose Location", rows))

        def fail(e):
            if gen != self._geo_gen:
                return
            self.geocoding = False
            self.app.toast("Can't look up locations right now")
        self.run_bg(lambda: weather.geocode(typed, country), done, fail)

    def _set_place(self, found, typed):
        st = self.app.settings
        saveropts.put_extra(st, "weather", "where", dict(found, typed=typed))
        self.app.saved(st.save())
        self.box.allow_fetch = True
        self.box.key = None

    def _pick_playlist(self):
        src = getattr(self.app, "sources", None)
        if src is None or not src.has_playlists():
            self.app.toast("No music playlists")
            return

        def done(res):
            if self not in self.app.stack:
                return
            items = [p for p in res[0] if p.type == "playlist"]
            if not items:
                self.app.toast("No music playlists")
                return
            rows = [("None", lambda: self._set_playlist(None))]
            rows += [(p.title, lambda p=p: self._set_playlist(p)) for p in items]
            from .menu import MenuScreen
            self.app.push(MenuScreen(self.app, self, "Music Playlist", rows))

        def fail(e):
            self.app.toast("Can't load playlists")
        self.run_bg(lambda: src.playlists("audio", self.app.settings), done, fail)

    def _set_playlist(self, playlist):
        st = self.app.settings
        saveropts.put_extra(st, "weather", "playlist", None if playlist is None else {
            "id": playlist.id, "server_id": playlist.server_id, "title": playlist.title})
        self.app.saved(st.save())

    def _confirm_restore(self):
        from .system import ConfirmDialog

        def restore():
            st = self.app.settings
            opts = dict(st["saver_opts"] or {})
            current = dict(opts.get("aquarium") or {})
            music = current.get("music")
            if music is None:
                opts.pop("aquarium", None)
            else:
                opts["aquarium"] = {"music": music}
            st["saver_opts"] = opts
            self.app.saved(st.save())
        self.app.overlay(ConfirmDialog(self.app, self, "Restore Aquarium defaults?", "Restore",
                                       restore))


class SetScreen(Screen):
    """A list of items, each On or Off; A, Left or Right changes it. At least one stays On.
    rows: (key, label) or ("head", label) for a group heading; get() the keys On; put(keys)."""

    def __init__(self, app, title, rows, get, put, name="SET"):
        super().__init__(app)
        self.title, self.all, self.get, self.put = title, rows, get, put
        self.name = name
        self.keys = [k for k, _l in rows if k != "head"]
        self.focus = 0
        self.top = 0

    def handle(self, a):
        st = self.app.settings
        if a in (inputs.UP, inputs.DOWN):
            self.focus = max(0, min(len(self.keys) - 1,
                                    self.focus + (1 if a == inputs.DOWN else -1)))
        elif a in (inputs.OK, inputs.LEFT, inputs.RIGHT):
            on = list(self.get())
            k = self.keys[self.focus]
            if k in on and len(on) > 1:
                on.remove(k)
            elif k in on:
                if hasattr(self.app, "toast"):
                    self.app.toast("Keep at least one screen saver on")
                return
            else:
                on.append(k)
            self.put([x for x in self.keys if x in on])
            self.app.saved(st.save())
        elif a == inputs.BACK:
            self.app.pop()

    def update(self):
        return False

    def draw(self, s):
        draw.background(s)
        self.topbar(s, self.title)
        on = self.get()
        rows = [("head", "", lb, "") if k == "head" else
                ("choice", k, lb, "On" if k in on else "Off") for k, lb in self.all]
        listlayout.draw_list(self, s, rows, self.focus)
        k = self.keys[self.focus] if self.keys else None
        self.hintbar(s, [("A", "Turn Off" if k in on else "Turn On"), ("B", "Back")])


def shuffle_set_screen(app):
    """Shuffle's savers: every type but Shuffle."""
    st = app.settings
    keys = [k for k in saveropts.SAVERS if k != "shuffle"]
    return SetScreen(app, "Shuffle Screen Savers", [(k, saveropts.label(k)) for k in keys],
                     lambda: saveropts.shuffle_set(st),
                     lambda on: saveropts.put_extra(st, "shuffle", "set", on), "SHUFFLE SAVERS")
