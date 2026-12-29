"""Settings > Screen > Theme: the themes as rows on the left, a preview
on the right. A move applies the theme to the whole screen at once; A keeps it, B puts the old
one back."""
import os

import pygame

from .. import config, draw, images, inputs, theme, tokens
from ..overlay import icon
from ..tokens import C
from . import Screen, listlayout

LIST_W = 176
GAP = tokens.DIALOG_PAD
ART_SIZE = (360, 150)


class ThemeScreen(Screen):
    name = "THEME"

    def __init__(self, app):
        super().__init__(app)
        self.keys = list(theme.THEMES)
        self.old = app.settings["theme"]
        self.current = theme.THEMES.get(self.old, theme.STOCK).key
        self.focus = self.keys.index(self.current)
        self.art = None
        self.top = 0
        self.dirty = True

    def _try(self, key):
        self.app.settings["theme"] = key
        self.app.apply_theme()

    def handle(self, a):
        self.dirty = True
        st = self.app.settings
        if a in (inputs.UP, inputs.DOWN):
            n = self.focus + (1 if a == inputs.DOWN else -1)
            if 0 <= n < len(self.keys):
                self.focus = n
                self._try(self.keys[n])
        elif a == inputs.OK:
            if st["theme"] != self.keys[self.focus]:
                self._try(self.keys[self.focus])
            self.app.saved(st.save())
            self.app.pop()
        elif a == inputs.BACK:
            if st["theme"] != self.old:
                self._try(self.old)
                self.app.saved(st.save())                    # a worker save may have written the preview
            self.app.pop()

    def update(self):
        d, self.dirty = self.dirty, False
        return d

    def draw(self, s):
        sf = self.safe
        s.fill(C["bg"])
        self.topbar(s, "Theme")
        rows = [("theme", k, theme.THEMES[k].name, "") for k in self.keys]
        listlayout.draw_list(self, s, rows, self.focus, width=LIST_W,
                             current=lambda r: r[1] == self.current)
        x, _full, y0, y1 = listlayout.area(self)
        self.preview(s, x + LIST_W + GAP, y0, 640 - sf["right"], y1)
        self.hintbar(s, [("A", "Select"), ("B", "Cancel")])

    def preview(self, s, x0, y0, x1, y1):
        """Show the same movie in each theme so the colors are easy to compare."""
        w = x1 - x0
        bw, bh = tokens.DETAIL["btn"]
        title_h = tokens.TYPE["title"][2]
        meta_h = tokens.TYPE["small"][2]
        room = y1 - y0 - title_h - meta_h - bh - tokens.PROGRESS_H
        art_h = draw.even(w * ART_SIZE[1] / ART_SIZE[0])
        gap = tokens.INSET if room >= art_h + 2 * tokens.INSET else tokens.BTN_GAP
        h = min(art_h, room - 2 * gap)
        if self.art is None or self.art.get_size() != (w, h):
            path = os.path.join(config.APP_DIR, "art", "theme-preview.png")
            art = images.fit(pygame.image.load(path), w, h)
            self.art = images.apply_gain(art, tokens.GAIN["art"])
        s.blit(self.art, (x0, y0))
        draw.progress(s, x0, y0 + h, w, 42 / 105)

        y = y0 + h + tokens.PROGRESS_H + gap
        draw.text(s, "The Last Orbit", "title", C["text"], x0, y, w=w)
        y += title_h
        draw.text(s, "1986   •   Sci-Fi   •   1h 45m", "small", C["text2"], x0, y, w=w)
        y += meta_h + gap
        x = x0
        for name in ("play", "restart", "more"):
            draw.button(s, (x, y, bw, bh), kind="primary" if name == "play" else "secondary",
                        icon=lambda surf, ix, iy, col, key=name: icon(surf, key, ix, iy, col))
            x += bw + tokens.BTN_GAP
        draw.text(s, "Resume 42:00", "small", C["dim"], x + tokens.BTN_GAP, y + 8,
                  w=x1 - x - tokens.BTN_GAP)
