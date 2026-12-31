"""Playback overlay: pygame draws the control bar, lists and toasts; mpv shows them with
overlay-add (measured on the box: 0 dropped frames).

The playback bar uses premultiplied controls on a gradient. Other panels use
an opaque image and a feathered alpha mask after the flicker filter.
mpv receives premultiplied BGRA data in shared memory.

Updates are event driven. After an overlay-add, the file of that component is not written
again until mpv replies; a change in between is kept and the latest one is sent then.
Backgrounds can reach the screen edge; text and controls stay inside settings["safe"].
"""
import os

import pygame

from . import draw, fonts, log, tokens
from .tokens import C

L = log.get("overlay")

BAR, PANEL, TOAST, SKIP = 0, 1, 2, 3
PREVIEW = 10
FRAME0 = 4                   # 4..7: focus frame edges around the small Up Next video
ALPHA = tokens.OVERLAY_ALPHA
FEATHER = (58, 172)          # first rows of an edge: the [1 2 1] response, so no edge flicker

BAR_H = 132                  # content height above the bottom safe margin
MINI_H = 48
PAUSE_EXTRA = 40
BTN_W, BTN_H, BTN_GAP = tokens.ICON_BTN_W, tokens.CTRL_H, tokens.BTN_GAP


def _even(v):
    return int(v) & ~1


def shm_dir():
    return "/dev/shm" if os.path.isdir("/dev/shm") and os.access("/dev/shm", os.W_OK) else "/tmp"


# ---------------------------------------------------------------- bytes

_masks = {}


def mask(w, h, radius=0):
    key = (w, h, radius)
    m = _masks.get(key)
    if m is None:
        m = pygame.Surface((w, h), pygame.SRCALPHA, 32)
        m.fill((255, 255, 255, ALPHA))
        for i, a in enumerate(FEATHER):
            if i < h:
                m.fill((255, 255, 255, a), (0, i, w, 1))
                m.fill((255, 255, 255, a), (0, h - 1 - i, w, 1))
        if radius:
            shape = pygame.Surface((w, h), pygame.SRCALPHA)
            draw.rounded(shape, "white", shape.get_rect(), radius)
            m.blit(shape, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        _masks[key] = m
    return m


def _bar_pixels(controls, mode, fade):
    """Composite the filtered controls over the fade without keying out dark artwork."""
    w, h = controls.get_size()

    def build():
        bg = pygame.Surface((w, h + fade), pygame.SRCALPHA)
        for y in range(0, h + fade, 2):
            t = min(1, y / (fade + h * 0.56))
            bg.fill((*C["bg"], round(210 * t * (2 - t))), (0, y, w, 2))
        return bg.premul_alpha()

    bg = draw.cached(("bar_gradient", w, h, fade), build).copy()
    fg = draw.filtered_alpha(controls, mode)
    bg.blit(fg, (0, fade - int(mode != "off")), special_flags=pygame.BLEND_PREMULTIPLIED)
    return pygame.image.tobytes(bg, "BGRA")


def to_bgra(opaque, flicker=None, mode="off", component=None):
    """Opaque surface -> premultiplied BGRA bytes for overlay-add."""
    w, h = opaque.get_size()
    src = flicker.apply(opaque, mode) if (flicker is not None and mode != "off") else opaque
    s = pygame.Surface((w, h), pygame.SRCALPHA, 32)
    s.blit(src, (0, 0))
    radius = tokens.RADIUS if component == SKIP else (
        2 * tokens.RADIUS if component in (PANEL, TOAST, BANNER) else 0)
    alpha = mask(w, h, radius)
    s.blit(alpha, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    s = s.premul_alpha()
    return pygame.image.tobytes(s, "BGRA")


# ---------------------------------------------------------------- renderer

class _Comp:
    def __init__(self, cid):
        self.cid = cid
        self.path = os.path.join(shm_dir(), "batoplex-%d-ov%d.bgra" % (os.getpid(), cid))
        self.shown = False
        self.sig = None
        self.pending = False      # overlay-add sent, no reply yet
        self.queued = None        # latest (x, y, w, h, draw_fn, sig) while pending
        self.flt = None


class OverlayRenderer:
    """Owns the overlay ids of one mpv. cmd(*args, cb=None) sends to mpv."""

    def __init__(self, cmd, settings):
        self.cmd = cmd
        self.settings = settings
        self.comps = {}
        self.text_mode = False            # overlay-add failed: toasts go through show-text
        self.osd = (641, 480)
        self.sent = 0

    def _comp(self, cid):
        c = self.comps.get(cid)
        if c is None:
            c = self.comps[cid] = _Comp(cid)
        return c

    def show(self, cid, x, y, w, h, draw_fn, sig=None):
        """Show component cid at (x, y), size (w, h). draw_fn(surface) draws it opaque.
        sig: any value; when it equals the shown one, nothing is sent."""
        c = self._comp(cid)
        if sig is not None:                 # a theme change draws the overlay again
            from . import theme
            sig = (theme.version, sig)
        if sig is not None and c.shown and sig == c.sig and not c.pending:
            return
        if c.pending:
            # The frame in flight already has this sig: drop any older queued frame too.
            c.queued = None if (sig is not None and sig == c.sig) else (x, y, w, h, draw_fn, sig)
            return
        self._send(c, x, y, w, h, draw_fn, sig)

    def _send(self, c, x, y, w, h, draw_fn, sig):
        x, y, w, h = int(x), _even(y), int(w), _even(h)
        mode = self.settings["flicker_filter"]
        if c.cid == BAR:
            controls = pygame.Surface((w, h), pygame.SRCALPHA)
            draw_fn(controls)
            fade = min(tokens.SPACE[6], y)
            data = _bar_pixels(controls, mode, fade)
            y, h = y - fade, h + fade
        else:
            surf = draw.opaque_surface((w, h))
            surf.fill(C["bg"])
            draw_fn(surf)
            if c.flt is None or c.flt.size != (w, h):
                c.flt = draw.FlickerFilter((w, h))
            data = to_bgra(surf, c.flt, mode, c.cid)
        try:
            fd = os.open(c.path, os.O_WRONLY | os.O_CREAT, 0o600)
            try:
                os.ftruncate(fd, len(data))
                os.pwrite(fd, data, 0)
            finally:
                os.close(fd)
        except OSError as e:
            L.info("overlay write failed: %s", e)
            return
        args = ["overlay-add", c.cid, x, y, c.path, 0, "bgra", w, h, w * 4]
        ow, oh = self.osd
        if (ow, oh) != (641, 480) and ow and oh:     # dev window: scale to the OSD size
            sx, sy = ow / 641.0, oh / 480.0
            args = ["overlay-add", c.cid, int(x * sx), int(y * sy), c.path, 0, "bgra", w, h,
                    w * 4, int(w * sx), int(h * sy)]
        c.pending, c.shown, c.sig = True, True, sig
        self.sent += 1

        def ack(err, _data, c=c):
            c.pending = False
            if err not in (None, "success"):
                L.info("overlay-add failed (%s); using text mode", err)
                self.text_mode = True
                return
            if c.queued and c.shown:
                q, c.queued = c.queued, None
                if q[5] is None or q[5] != c.sig:
                    self._send(c, *q)
        if self.cmd(*args, cb=ack) is None:
            c.pending = False

    def hide(self, cid):
        c = self.comps.get(cid)
        if c is None or not c.shown:
            return
        c.shown, c.sig, c.queued = False, None, None
        self.cmd("overlay-remove", cid)

    def cleanup(self):
        for c in self.comps.values():
            try:
                os.unlink(c.path)
            except OSError:
                pass


# ---------------------------------------------------------------- drawing
# Every component draws with the draw.py helpers: panels raised (the
# mask makes them 230 alpha), text in text and text2 (never dim: over a white picture dim
# fails), buttons and focus as in the UI. Overlays are cuts: no animation (each frame costs
# an IPC call).

class Recorder:
    """Records the line box of each text a draw function makes, and the box of the component
    it lies in (tests check both: text inside its component and inside the safe area)."""

    def __init__(self):
        self.rects = []
        self.boxes = []
        self.colors = []
        self.texts = []

    def text(self, surf, s, style, color, x, y, w=None, align="left", ox=0, oy=0):
        used = draw.text(surf, s, style, color, x, y, w=w, align=align)
        tx = x - used if align == "right" else (x + ((w or 0) - used) // 2 if align == "center" else x)
        line = fonts.style(style)[1]
        self.rects.append(pygame.Rect(tx + ox, draw.even(y) + oy, used, line))
        sw, sh = surf.get_size()
        self.boxes.append(pygame.Rect(ox, oy, sw, sh))
        self.colors.append(tuple(color))
        self.texts.append(s)
        return used


fmt_time = draw.fmt_time


def icon(surf, name, x, y, col):
    """24 px playback icons on whole pixels; every stroke 2 or 4 px, horizontal edges on even
    rows."""
    if name == "play":
        pygame.draw.polygon(surf, col, [(x + 6, y + 2), (x + 6, y + 22), (x + 21, y + 12)])
    elif name == "trailer":
        draw.frame(surf, col, (x + 1, y + 2, 22, 20), 2)
        pygame.draw.polygon(surf, col, [(x + 9, y + 6), (x + 9, y + 18), (x + 17, y + 12)])
    elif name == "pause":
        surf.fill(col, (x + 5, y + 2, 5, 20))
        surf.fill(col, (x + 14, y + 2, 5, 20))
    elif name == "prev":
        surf.fill(col, (x + 3, y + 2, 4, 20))
        pygame.draw.polygon(surf, col, [(x + 21, y + 2), (x + 21, y + 22), (x + 8, y + 12)])
    elif name == "next":
        surf.fill(col, (x + 17, y + 2, 4, 20))
        pygame.draw.polygon(surf, col, [(x + 3, y + 2), (x + 3, y + 22), (x + 16, y + 12)])
    elif name == "subs":     # speech box with two text lines
        draw.frame(surf, col, (x + 3, y + 4, 18, 14), 2)
        surf.fill(col, (x + 6, y + 8, 8, 2))
        surf.fill(col, (x + 6, y + 12, 12, 2))
        pygame.draw.polygon(surf, col, [(x + 6, y + 20), (x + 12, y + 20), (x + 6, y + 24)])
    elif name == "stop":
        surf.fill(col, (x + 4, y + 4, 16, 16))
    elif name == "restart":  # play from start: a bar and a play triangle
        surf.fill(col, (x + 3, y + 2, 4, 20))
        pygame.draw.polygon(surf, col, [(x + 9, y + 2), (x + 9, y + 22), (x + 22, y + 12)])
    elif name == "check":    # mark as played
        pygame.draw.lines(surf, col, False, [(x + 3, y + 12), (x + 9, y + 18), (x + 21, y + 6)], 4)
    elif name == "more":     # three dots
        for k in (3, 10, 17):
            surf.fill(col, (x + k, y + 10, 4, 4))
    elif name == "uncheck":  # mark as unplayed: an open ring
        pygame.draw.circle(surf, col, (x + 12, y + 12), 10, 4)
    elif name == "shuffle":  # two crossed arrows
        pygame.draw.line(surf, col, (x + 2, y + 6), (x + 17, y + 18), 4)
        pygame.draw.line(surf, col, (x + 2, y + 18), (x + 17, y + 6), 4)
        pygame.draw.polygon(surf, col, [(x + 16, y + 2), (x + 22, y + 6), (x + 16, y + 10)])
        pygame.draw.polygon(surf, col, [(x + 16, y + 14), (x + 22, y + 18), (x + 16, y + 22)])
    elif name in ("repeat", "repeat_one"):   # two arrows in a loop
        surf.fill(col, (x + 3, y + 6, 14, 4))          # top line, arrow to the right
        pygame.draw.polygon(surf, col, [(x + 16, y + 2), (x + 22, y + 8), (x + 16, y + 14)])
        surf.fill(col, (x + 3, y + 6, 4, 8))
        surf.fill(col, (x + 7, y + 14, 14, 4))         # bottom line, arrow to the left
        pygame.draw.polygon(surf, col, [(x + 8, y + 10), (x + 2, y + 16), (x + 8, y + 22)])
        surf.fill(col, (x + 17, y + 10, 4, 8))
        if name == "repeat_one":
            surf.fill(col, (x + 10, y + 10, 4, 4))
    elif name == "queue":    # three lines, the last two shorter, and a play mark
        for k, lw in ((4, 16), (12, 10), (20, 10)):
            surf.fill(col, (x + 2, y + k, lw, 4))
        pygame.draw.polygon(surf, col, [(x + 15, y + 12), (x + 15, y + 22), (x + 22, y + 17)])
    elif name in ("bookmark", "bookmark_on"):   # Watchlist: outline = not on it, filled = on it
        pts = [(x + 5, y + 2), (x + 19, y + 2), (x + 19, y + 22), (x + 12, y + 16), (x + 5, y + 22)]
        if name == "bookmark_on":
            pygame.draw.polygon(surf, col, pts)
        else:
            pygame.draw.lines(surf, col, True, pts, 2)
            surf.fill(col, (x + 5, y + 2, 14, 2))
    elif name == "episodes":     # three list bars
        for k in (5, 11, 17):
            surf.fill(col, (x + 3, y + k, 18, 2))
    elif name == "visualizer":   # four level bars of different heights
        for k, hgt in ((1, 10), (7, 20), (13, 14), (19, 6)):
            surf.fill(col, (x + k, y + 22 - hgt, 4, hgt))


def _icon(name):
    return lambda surf, x, y, col, n=name: icon(surf, n, x, y, col)


def preview_rect(safe, bar, target, duration):
    w, h = tokens.SEEK_PREVIEW
    left, right = safe["left"], tokens.CANVAS_W - safe["right"]
    center = left + round((right - left) * target / duration)
    top = bar_top(safe) if bar else mini_top(safe)
    return max(left, min(center - w // 2, right - w)), top - h - tokens.PREVIEW_GAP, w, h


def preview_image(data):
    """Decode on the display thread. Keep the entire frame inside the preview."""
    import io
    try:
        img = pygame.image.load(io.BytesIO(data), "frame.jpg")
        w, h = tokens.SEEK_PREVIEW
        box = img.get_rect().fit((0, 0, w, h))
        return pygame.transform.smoothscale(img, (box.w, _even(box.h)))
    except (ValueError, TypeError, pygame.error):
        return None


def draw_preview(surf, img):
    rect = img.get_rect(center=surf.get_rect().center)
    rect.y = _even(rect.y)
    surf.blit(img, rect)


def bar_top(safe):
    return _even(480 - safe["bottom"] - BAR_H)


def draw_bar(surf, m, safe, rec=None, oy=0):
    """Full control bar: title & end time at top, seekbar in the middle, action buttons
    below (matching Now Playing so Up -> seekbar and Down -> buttons)."""
    rec = rec or Recorder()
    left, right = safe["left"], 640 - safe["right"]
    w = right - left
    paused = m.get("paused", False)
    extra = PAUSE_EXTRA if paused else 0
    meta = " • ".join(p for p in (m.get("sleep"), m.get("ends") if paused else "") if p)
    mw = draw.width(meta, "small") + tokens.INSET if meta else 0
    if meta:
        rec.text(surf, meta, "small", C["text2"], right, extra + 12, align="right", oy=oy)
    title = m.get("title", "")
    logo = m.get("logo")
    episode = m.get("episode") if paused else None
    if logo is not None:
        box = logo.get_rect().fit((left, 0, min(w - mw, tokens.HOME["logo"][0]),
                                   40 if episode else tokens.HOME["logo"][1]))
        box.h = _even(box.h)
        surf.blit(pygame.transform.smoothscale(logo, box.size), (left, extra + (4 if episode else 36) - box.h))
    else:
        style = "title" if paused else "body"
        rec.text(surf, title, style, C["text"], left, 6 if paused else 12, w=w - mw, oy=oy)
    if episode:
        rec.text(surf, episode, "small", C["text2"], left, extra + 12, w=w - mw, oy=oy)
    _seek(surf, m, left, w, extra + 46, rec, oy, focus=m.get("focus_row", "seek") == "seek")
    bx = left
    for i, (ic, _lbl) in enumerate(m.get("buttons") or []):
        foc = m.get("focus_row") == "buttons" and i == m.get("focus_btn", 0)
        draw.transport(surf, pygame.Rect(bx, extra + 86, BTN_W, BTN_H), _icon(ic), foc)
        bx += BTN_W + BTN_GAP
    if m.get("focus_row") == "buttons" and m.get("buttons"):
        btn_lbl = m["buttons"][m.get("focus_btn", 0)][1]
        room = max(0, right - bx - 8)
        rec.text(surf, btn_lbl, "small", C["text2"], right, extra + 94, w=room, align="right", oy=oy)
    return rec


def _seek(surf, m, left, w, y, rec, oy, focus=True):
    draw.seekbar(surf, left, y, w, m.get("pos_s", 0), m.get("dur_s"), focused=focus,
                 scrub_s=m.get("scrub_s"), markers=m.get("markers") or (),
                 chapters=m.get("chapters") or (), rec=rec, oy=oy)
    if m.get("scrub_s") is not None and m.get("dur_s"):
        # Show dim tick at original playback position plus signed delta / speed tier.
        orig = max(0.0, min(1.0, (m.get("pos_s") or 0) / m["dur_s"]))
        ox_tick = left + int(w * orig)
        draw.rect(surf, C["dim"], (ox_tick - 1, y - 4, 2, 12))
        delta = int(m["scrub_s"] - (m.get("pos_s") or 0))
        sign = "+" if delta >= 0 else "-"
        tag = "%s%s" % (sign, fmt_time(abs(delta)))
        if m.get("scrub_speed"):
            tag += " • %s" % m["scrub_speed"]
        rec.text(surf, tag, "small", C["text"], left, y + 12, w=w, align="center", oy=oy)


ROW_H = tokens.ROW_PITCH


def panel_rect(n_rows, safe):
    """Track panel: wider than MENU_W (up to 420 px) so language/codec/SDH tags stay legible."""
    x0, _y0, x1, y1 = draw.safe_box(safe)
    w = min(420, x1 - x0)
    h = draw.menu_h(max(1, n_rows))
    return x1 - w, _even(y1 - 8 - h), w, h


def draw_panel(surf, m, rec=None, ox=0, oy=0):
    """m: tab ("sub"|"audio"), rows [(label, active)], focus (visible index), more_up/down.
    The tabs sit in the 44 px header (draw.tabs; the focus is in the rows, so the selected tab
    is underlined); the chosen track has a check."""
    rec = rec or Recorder()
    w, h = surf.get_size()
    draw.panel_fill(surf, (0, 0, w, h))
    pad = tokens.PANEL_PAD
    sel = 0 if m["tab"] == "sub" else 1
    cx = w - pad - tokens.INSET - tokens.CUE
    draw.tabs(surf, ["Subtitles", "Audio"], sel, False, pad + tokens.INSET - 12, cx - 24, 8,
              rec=rec, ox=ox, oy=oy, bg=C["raised"])
    draw.triangle_left(surf, C["dim"], cx - 18, 18, size=8)
    draw.triangle_right(surf, C["dim"], cx - 6, 18, size=8)
    y = 44
    n = len(m["rows"])
    for i, (label, active) in enumerate(m["rows"]):
        if m.get("more_down") and i == n - 1:      # keep the label clear of the down cue
            label = draw.ellipsize(fonts.style("label")[0], label,
                                   w - 2 * pad - 2 * tokens.INSET - 32 - tokens.CUE - 8)
        draw.row(surf, (pad, y, w - 2 * pad), label, focused=i == m["focus"],
                 mark=_icon("check") if active else None, rec=rec, ox=ox, oy=oy)
        y += ROW_H
    if m.get("more_up"):
        draw.triangle(surf, C["text2"], cx, 16, up=True, size=tokens.CUE)
    if m.get("more_down") and n:
        # On the last row, left of the check column; the row's label is cut short above.
        ly = 44 + (n - 1) * ROW_H
        draw.triangle(surf, C["ink"] if m["focus"] == n - 1 else C["text2"], cx - 32, ly + 14,
                      up=False, size=tokens.CUE)
    return rec


def menu_fit(safe):
    """Playback menu rows that fit between the safe edges (7 at most); more rows scroll."""
    return draw.menu_fit(safe)


def menu_rect(n_rows, safe):
    """Playback menu: the UI menu, in the same place as the track panel."""
    return draw.menu_rect(safe, max(1, min(n_rows, menu_fit(safe))))


def draw_menu(surf, rows, focus, rec=None, ox=0, oy=0, top=0, fit=None, title="Playback",
              checked=None):
    """checked: the index of the chosen value (a check on its row), or None."""
    rec = rec or Recorder()
    w, h = surf.get_size()
    marks = {checked: _icon("check")} if checked is not None else None
    draw.menu_panel(surf, (0, 0, w, h), title, rows, focus, top=top, fit=fit, rec=rec,
                    ox=ox, oy=oy, marks=marks)
    return rec


SKIP_H, SKIP_SHOW_S = tokens.CTRL_H, 8.0


def skip_rect(label, safe, bar_open):
    """Skip Intro / Skip Credits: bottom right, above the bar or the mini bar."""
    w = 24 + 8 + draw.width(label, "label") + 2 * tokens.BTN_PAD
    above = bar_top(safe) if bar_open else mini_top(safe)
    return 640 - safe["right"] - w, _even(above - 8 - SKIP_H), w, SKIP_H


def draw_skip(surf, label, rec=None, ox=0, oy=0, focused=True):
    """Skip Intro / Skip Credits button with an [A] glyph badge."""
    rec = rec or Recorder()
    w, h = surf.get_size()
    if focused:
        draw.focus_fill(surf, (0, 0, w, h))
        fg, bg = C["ink"], C["focus"]
    else:
        draw.panel_fill(surf, (0, 0, w, h))
        fg, bg = C["text"], C["raised"]
    if not focused:
        rec.text(surf, label, "label", fg, 0, 8, w=w, align="center", ox=ox, oy=oy)
        return rec
    gx, gy = tokens.BTN_PAD, (h - 24) // 2
    pygame.draw.circle(surf, fg, (gx + 12, gy + 12), 12)
    f = fonts.get("bold", 16)
    img = f.render("A", True, bg)
    surf.blit(img, (gx + 12 - img.get_width() // 2, _even(gy + 12 - img.get_height() // 2)))
    rec.text(surf, label, "label", fg, gx + 24 + 8, 8, ox=ox, oy=oy)
    return rec


def mini_top(safe):
    return _even(480 - safe["bottom"] - MINI_H)


def draw_mini(surf, m, safe, rec=None, oy=0):
    """Seek line and times only, shown for a moment after a seek."""
    rec = rec or Recorder()
    left, right = safe["left"], 640 - safe["right"]
    _seek(surf, m, left, right - left, 12, rec, oy)   # the 20 px knob clears the feather
    return rec


def toast_rect(msg, safe):
    """The UI toast: safe left, safe top. No clock shows in playback."""
    return draw.toast_rect(msg, safe)


def draw_toast(surf, msg, rec=None, ox=0, oy=0):
    rec = rec or Recorder()
    w, h = surf.get_size()
    draw.toast(surf, msg, (0, 0, w, h), rec=rec, ox=ox, oy=oy)
    return rec


CARD_W, CARD_H = 400, 96


def card_rect(safe):
    """Start card: centred in the safe area."""
    left, right = safe["left"], 640 - safe["right"]
    w = min(CARD_W, right - left)
    x = left + (right - left - w) // 2
    y = _even(safe["top"] + (480 - safe["top"] - safe["bottom"] - CARD_H) // 2)
    return x, y, w, CARD_H


def draw_card(surf, title, rec=None, ox=0, oy=0, sub="Starting…", show_hints=True):
    """Show the title, status and optional cancel prompt."""
    rec = rec or Recorder()
    w, h = surf.get_size()
    pad = tokens.INSET
    draw.panel_fill(surf, (0, 0, w, h))
    rec.text(surf, title, "heading", C["text"], pad, 16, w=w - 2 * pad, ox=ox, oy=oy)
    hw = 24 + 8 + draw.width("Cancel", "small") if show_hints else 0
    rec.text(surf, sub or "Starting…", "body", C["text2"], pad, 56, w=w - 2 * pad - (hw + 16 if show_hints else 0),
             ox=ox, oy=oy)
    if show_hints:
        draw.hints(surf, [("B", "Cancel")], w - pad - hw, 56, hw, rec=rec, ox=ox, oy=oy)
    return rec


# ---------------------------------------------------------------- Live TV banner

BANNER = 8                   # the overlay id of the channel info banner (after FRAME0..3)
BANNER_H = 136
GUIDE = 9                    # the overlay id of the guide over the picture


def banner_rect(safe):
    """The safe width, at the safe bottom."""
    left, right = safe["left"], 640 - safe["right"]
    return left, _even(480 - safe["bottom"] - BANNER_H), right - left, BANNER_H


def draw_banner(surf, m, rec=None, ox=0, oy=0):
    """The channel info banner. m: number, name, title, line, frac, left, next, clock."""
    rec = rec or Recorder()
    w, h = surf.get_size()
    pad = tokens.INSET
    draw.panel_fill(surf, (0, 0, w, h))
    cw = rec.text(surf, m.get("clock", ""), "small", C["text2"], w - pad, 8, align="right",
                  ox=ox, oy=oy)
    nw = rec.text(surf, m["number"], "label", C["text2"], pad, 8, ox=ox, oy=oy)
    rec.text(surf, m["name"], "label", C["text"], pad + nw + 12, 8,
             w=w - 2 * pad - nw - 12 - cw - 16, ox=ox, oy=oy)
    rec.text(surf, m["title"], "heading", C["text"], pad, 36, w=w - 2 * pad, ox=ox, oy=oy)
    if m.get("line"):
        rec.text(surf, m["line"], "small", C["text2"], pad, 64, w=w - 2 * pad, ox=ox, oy=oy)
    lw = rec.text(surf, m["left"], "small", C["text2"], w - pad, 88, align="right", ox=ox, oy=oy)
    draw.progress(surf, pad, 98, w - 2 * pad - lw - 16, m.get("frac", 0))
    if m.get("next"):
        rec.text(surf, m["next"], "small", C["text2"], pad, 108, w=w - 2 * pad - lw - 16, ox=ox,
                 oy=oy)
    return rec


# ---------------------------------------------------------------- Up Next

UPNEXT_GAP = 16
UPNEXT_PAD = tokens.INSET
THUMB_RATIO = 9 / 16.0
FRAME_T = 4                  # focus frame around the small video (even, so no odd edge rows)
STILL_Q = "Are you still watching?"


def upnext_video_box(safe):
    """Top-left 4:3 box for the small video during Up Next (x, y, w, h)."""
    left, right = safe["left"], 640 - safe["right"]
    vw = _even(min(320, (right - left - UPNEXT_GAP) * 0.58))
    return left, _even(safe["top"]), vw, _even(vw * 3 // 4)


def upnext_card_rect(safe, still=False, show_hints=True):
    """Right of the small video, its top at the safe top; the height from the content."""
    x, y, vw, _vh = upnext_video_box(safe)
    cx = x + vw + UPNEXT_GAP
    w = 640 - safe["right"] - cx
    iw = w - 2 * UPNEXT_PAD
    if still:
        h = 16 + 28 * len(draw.wrap(STILL_Q, "heading", iw, 2)) + 8 + 72 + 12 + \
            2 * tokens.CTRL_H + tokens.BTN_GAP
    else:
        h = 40 + _even(iw * THUMB_RATIO) + 12 + 92 + 24 + (24 if show_hints else 0)
    return cx, y, w, _even(h + UPNEXT_PAD)


def upnext_thumb_size(safe):
    """The still in the Up Next card (w, h)."""
    _x, _y, w, _h = upnext_card_rect(safe)
    iw = w - 2 * UPNEXT_PAD
    return iw, _even(iw * THUMB_RATIO)


def upnext_frame_rects(safe):
    """Four thin overlays that outline the small video when it has focus."""
    x, y, w, h = upnext_video_box(safe)
    t = FRAME_T
    return [(x - t, y - t, w + 2 * t, t), (x - t, y + h, w + 2 * t, t),
            (x - t, y, t, h), (x + w, y, t, h)]


def draw_frame_edge(surf):
    surf.fill(C["focus"])


def draw_upnext(surf, m, rec=None, ox=0, oy=0):
    """Up Next card. m: show, line (S1 E5), title, count (seconds or None), still (bool),
    focus ("next" | "video" | "continue" | "stop"), img (surface or None)."""
    rec = rec or Recorder()
    w, h = surf.get_size()
    draw.panel_fill(surf, (0, 0, w, h))
    pad = UPNEXT_PAD
    iw = w - 2 * pad
    if m.get("still"):
        lines = draw.wrap(STILL_Q, "heading", iw, 2)
        for i, ln in enumerate(lines):
            rec.text(surf, ln, "heading", C["text"], pad, 16 + 28 * i, w=iw, ox=ox, oy=oy)
        y = 16 + 28 * len(lines) + 8
        rec.text(surf, m.get("show") or "", "label", C["text2"], pad, y, w=iw, ox=ox, oy=oy)
        if m.get("line"):
            rec.text(surf, m["line"], "label", C["text2"], pad, y + 24, w=iw, ox=ox, oy=oy)
        if m.get("still_left"):
            rec.text(surf, m["still_left"], "small", C["text2"], pad, y + 48, w=iw, ox=ox, oy=oy)
        by = y + 72 + 12
        for key, label in (("continue", "Continue"), ("stop", "Stop")):
            draw.button(surf, (pad, by, iw, tokens.CTRL_H), label,
                        focused=m.get("focus") == key, surface="raised", rec=rec, ox=ox, oy=oy)
            by += tokens.CTRL_H + tokens.BTN_GAP
        return rec
    rec.text(surf, "UP NEXT", "tag", C["text2"], pad, 12, ox=ox, oy=oy)
    th = _even(iw * THUMB_RATIO)
    art = pygame.Rect(pad, 40, iw, th)
    img = m.get("img")
    if img is not None:
        sub = img if img.get_size() == (iw, th) else pygame.transform.smoothscale(img, (iw, th))
        tile = pygame.Surface(art.size, pygame.SRCALPHA)
        draw.rounded(tile, "white", tile.get_rect())
        tile.blit(sub, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
        surf.blit(tile, art.topleft)
    else:
        draw.rounded(surf, C["track"], art)
    if m.get("focus") == "next":
        draw.home_frame(surf, art)
    y = art.bottom + 12
    rec.text(surf, m.get("show") or "", "heading", C["text"], pad, y, w=iw, ox=ox, oy=oy)
    if m.get("line"):
        rec.text(surf, m["line"], "label", C["text2"], pad, y + 32, w=iw, ox=ox, oy=oy)
    if m.get("title"):
        rec.text(surf, m["title"], "label", C["text"], pad, y + 60, w=iw, ox=ox, oy=oy)
    if m.get("paused"):
        rec.text(surf, "Paused", "label", C["text2"], pad, y + 92, w=iw, ox=ox, oy=oy)
    elif m.get("count") is not None:
        import math
        dial = pygame.Rect(pad, y + 92, 24, 24)
        pygame.draw.circle(surf, C["track"], dial.center, 12, 3)
        fraction = min(1, m["count"] / max(1, m.get("total", 10)))
        pygame.draw.arc(surf, C["accent"], dial, math.pi / 2, math.pi / 2 + math.tau * fraction, 3)
        rec.text(surf, "Starts in %ds" % m["count"], "body", C["text"], pad + 32, y + 90,
                 w=iw - 32, ox=ox, oy=oy)
    elif m.get("starting"):
        rec.text(surf, "Starting…", "label", C["text2"], pad, y + 92, w=iw, ox=ox, oy=oy)
    if m.get("show_hints", True):
        credits = m.get("focus") == "video" and not m.get("eof")
        hint = "A Credits • B Stop" if credits else "A Play • B Stop"
        rec.text(surf, hint, "small", C["text2"], pad, y + 118, w=iw, ox=ox, oy=oy)
    return rec
