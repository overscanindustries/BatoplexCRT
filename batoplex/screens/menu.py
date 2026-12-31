"""The shared menu: Start on any screen, and the More (…) button on Detail.

A list on the right over the dimmed screen, in the style of the playback track panel.
Rows come from Screen.menu_items(); Settings is always the last row.
"""
import pygame

from .. import draw, inputs, tokens
from . import Overlay

W, ROW_H, HEAD_H = tokens.MENU_W, tokens.ROW_PITCH, 44
ROWS = 7


class MenuScreen(Overlay):
    name = "MENU"

    def __init__(self, app, under, title, rows, current=None):
        """rows: [(label, fn)]; fn runs after the menu closes. current: index or set of
        indices showing a checkmark; focus opens on the first current index."""
        super().__init__(app, under)
        self.title = title
        self.rows = rows
        if current is None:
            self.current = set()
        elif isinstance(current, int):
            self.current = {current} if 0 <= current < len(rows) else set()
        else:
            self.current = {i for i in current if 0 <= i < len(rows)}
        self.focus = min(self.current) if self.current else 0
        self.top = 0
        if self.current:
            self._sync_top()

    def set_current(self, current):
        if current is None:
            self.current = set()
        elif isinstance(current, int):
            self.current = {current} if 0 <= current < len(self.rows) else set()
        else:
            self.current = {i for i in current if 0 <= i < len(self.rows)}
        if self.current:
            self.focus = min(self.current)
            self._sync_top()

    def _sync_top(self):
        vis = self.visible_rows()
        if self.focus < self.top:
            self.top = self.focus
        elif self.focus >= self.top + vis:
            self.top = self.focus - vis + 1
        self.top = max(0, min(self.top, max(0, len(self.rows) - vis)))

    def handle(self, a):
        n = len(self.rows)
        if not n:
            if a in (inputs.BACK, inputs.MENU):
                self.app.pop()
            elif a == inputs.QUIT:
                self.app.quit()
            return
        if a in (inputs.UP, inputs.DOWN):
            step = 1 if a == inputs.DOWN else -1
            if not getattr(self.app, "rep", False) and n > 1:
                self.focus = (self.focus + step) % n
            else:
                self.focus = max(0, min(n - 1, self.focus + step))
            self._sync_top()
            x, y, w, h = self.rect()
            self._press = pygame.Rect(x - 4, y - 4, w + 8, h + 8)
        elif a in (inputs.LB, inputs.RB, inputs.LT, inputs.RT):
            step = self.visible_rows() * (1 if a in (inputs.RB, inputs.RT) else -1)
            self.focus = max(0, min(n - 1, self.focus + step))
            self._sync_top()
            x, y, w, h = self.rect()
            self._press = pygame.Rect(x - 4, y - 4, w + 8, h + 8)
        elif a in (inputs.BACK, inputs.MENU):
            self.app.pop()
        elif a == inputs.OK:
            fn = self.rows[self.focus][1]
            if fn is not None:
                self.app.pop()
                fn()
        elif a == inputs.QUIT:
            self.app.quit()

    def visible_rows(self):
        """Rows that fit the safe height (7 at most): the menu never starts above the safe top."""
        st = getattr(self.app, "settings", None)
        return draw.menu_fit(st["safe"] if st is not None else tokens.SAFE, ROWS)

    def rect(self):
        fit = self.visible_rows()
        x, y, w, h = draw.menu_rect(self.safe, min(fit, len(self.rows)))
        pad = 2 * (tokens.PANEL_PAD + tokens.INSET) + (12 if len(self.rows) > fit else 0)
        need = max((draw.width(label, "label") for label, _ in self.rows), default=0) + pad
        extra = max(0, min(tokens.MENU_EXTRA, x - self.safe["left"], need - w))
        return x - extra, y, w + extra, h

    def row_labels(self):
        return [label for label, _ in self.rows]

    def draw(self, s):
        from ..overlay import icon
        self.draw_under(s)
        marks = {i: (lambda sf, x, y, col: icon(sf, "check", x, y, col))
                 for i in self.current}
        disabled = {i for i, r in enumerate(self.rows) if r[1] is None}
        draw.menu_panel(s, self.rect(), self.title, self.row_labels(), self.focus,
                        top=self.top, fit=self.visible_rows(), marks=marks, disabled=disabled)
