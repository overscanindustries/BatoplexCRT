"""Display checks based on the 240p Test Suite, adapted for the 640 x 480 canvas."""
import time
from collections.abc import Callable
from dataclasses import dataclass

import pygame

from .. import draw, inputs, tokens
from ..tokens import CANVAS_H as H
from ..tokens import CANVAS_W as W
from ..tokens import C
from . import Screen, listlayout

# These are full-range RGB signal values. The menu theme must not change them.
WHITE, BLACK = (255, 255, 255), (0, 0, 0)
RED, GREEN, BLUE = (255, 0, 0), (0, 255, 0), (0, 0, 255)
PURITY = (WHITE, RED, GREEN, BLUE)
LABEL_S = 1.5


def _gray(percent):
    return (round(255 * percent / 100),) * 3


def grid240(s, _v):
    """40 by 30 cells. Share each two-row edge between adjacent cells."""
    s.fill(BLACK)
    for y in range(0, H, 16):
        for x in range(0, W, 16):
            color = RED if x in (0, W - 16) or y in (0, H - 16) else WHITE
            s.fill(color, (x, y, 16, 2))
            s.fill(color, (x, y, 2, 16))
            s.fill(color, (x + 8, y + 8, 2, 2))
    # Close the red boxes on all four sides, including the two shared edges.
    pygame.draw.rect(s, RED, (0, 0, W, H), 2)
    pygame.draw.rect(s, RED, (14, 14, W - 28, H - 28), 2)
    pygame.draw.rect(s, WHITE, (16, 16, W - 32, H - 32), 2)


def monoscope(s, _v):
    """Use paired rows for the curved edges so both fields show the same targets."""
    chart = pygame.Surface((W // 2, H // 2))
    chart.fill(BLACK)
    for y in range(4, 240, 8):
        for x in range(4, 320, 8):
            chart.set_at((x, y), WHITE)
    # The outside of the red square measures 384 pixels on each axis.
    pygame.draw.rect(chart, RED, (64, 24, 192, 192), 2)
    pygame.draw.circle(chart, WHITE, (160, 120), 88, 1)
    for x in (36, 284):
        for y in (36, 204):
            pygame.draw.circle(chart, WHITE, (x, y), 24, 1)
            chart.fill(WHITE, (x - 8, y - 1, 16, 2))
            chart.fill(WHITE, (x - 1, y - 8, 2, 16))
    # Check beam alignment at the center and resolution at the four edges.
    chart.fill(WHITE, (0, 119, 320, 2))
    chart.fill(WHITE, (159, 0, 2, 240))
    for x, y in ((20, 112), (268, 112), (144, 4), (144, 220)):
        chart.fill(BLACK, (x, y, 32, 16))
        for i in range(0, 16, 2):
            chart.fill(WHITE, (x + i, y, 1, 16))
            chart.fill(WHITE, (x + 16, y + i, 16, 1))
    pygame.transform.scale(chart, (W, H), s)


def pluge(s, _v):
    """Full-range RGB has no below-black value. Mirror the near-black bars."""
    s.fill(BLACK)
    for i, percent in enumerate((100, 75, 50, 25)):
        s.fill(_gray(percent), (240, 80 + 80 * i, 160, 80))
    for x, percent in ((40, 8), (100, 4), (160, 2)):
        for left in (x, W - x - 32):
            s.fill(_gray(percent), (left, 80, 32, 320))


def white_level(s, _v):
    # A window limits the load on the tube during the contrast check.
    s.fill(BLACK)
    s.fill(WHITE, (160, 144, 320, 192))
    for i, percent in enumerate((92, 96, 98)):
        s.fill(_gray(percent), (192 + 96 * i, 168, 64, 144))


def ramp(s, _v):
    """Keep the full gradient and all eleven steps inside the visible picture."""
    s.fill(BLACK)
    for level in range(256):
        s.fill((level,) * 3, (64 + 2 * level, 0, 2, 240))
    s.fill(WHITE, (576, 0, 64, 240))
    for i in range(11):
        s.fill(_gray(i * 10), (56 + i * 48, 260, 48, 220))
    s.fill(WHITE, (584, 260, 56, 220))


def smpte(s, _v):
    """75% bars with matching blue components above and below the seam."""
    bars = ((191, 191, 191), (191, 191, 0), (0, 191, 191), (0, 191, 0),
            (191, 0, 191), (191, 0, 0), (0, 0, 191))
    for i, color in enumerate(bars):
        x, end = round(i * W / 7), round((i + 1) * W / 7)
        s.fill(color, (x, 0, end - x, 320))
        s.fill(BLACK if i % 2 else bars[6 - i], (x, 320, end - x, 40))
    # Align the full-range black strip with column six. Round shared boundaries once.
    s.fill(BLACK, (0, 360, W, H - 360))
    for i, color in enumerate(((0, 33, 76), WHITE, (50, 0, 106))):
        x, end = round(i * 5 * W / 28), round((i + 1) * 5 * W / 28)
        s.fill(color, (x, 360, end - x, H - 360))
    for i, percent in enumerate((0, 2, 4), start=15):
        x, end = round(i * W / 21), round((i + 1) * W / 21)
        s.fill(_gray(percent), (x, 360, end - x, H - 360))


def purity(s, v):
    s.fill(PURITY[v])


def sharpness(s, _v):
    """Black edges on gray reveal bright halos. Use a circular target and brick joints."""
    chart = pygame.Surface((W // 2, H // 2))
    gray = _gray(50)
    chart.fill(gray)
    for y in range(8, 240, 16):
        chart.fill(BLACK, (0, y, 320, 1))
        for x in range((y // 16 % 2) * 16, 320, 32):
            chart.fill(BLACK, (x, y, 1, 16))
    center = (160, 120)
    pygame.draw.circle(chart, gray, center, 68)
    pygame.draw.circle(chart, BLACK, center, 60, 1)
    for i in range(-2, 3):
        width = 1 if i < 0 else 2
        chart.fill(BLACK, (160 + 16 * i, 76, width, 88))
        chart.fill(BLACK, (116, 120 + 16 * i, 88, width))
    pygame.transform.scale(chart, (W, H), s)


def fine(s, _v):
    """Vertical lines provide a control for the vertical flicker filter."""
    s.fill(BLACK)
    for i, width in enumerate((8, 6, 4, 3, 2, 1)):
        left = 40 + 96 * i
        for x in range(left, left + 80, 2 * width):
            s.fill(WHITE, (x, 64, width, 152))
    for left, height in ((48, 4), (336, 2)):
        for y in range(264, 416, 2 * height):
            s.fill(WHITE, (left, y, 256, height))


@dataclass(frozen=True)
class Pattern:
    group: str
    name: str
    render: Callable
    purpose: str
    expected: str
    adjustment: str
    variants: tuple = ()

    @property
    def previews_filter(self):
        return self.render is fine

    def controls(self, button):
        text = f"Press {button} for help in the test."
        if self.variants:
            option = "filter" if self.previews_filter else "color"
            text = f"{button} for help. Use Left or Right to change the {option}."
        return text


PATTERNS = (
    Pattern("Geometry", "Classic Grid", grid240,
            "Check picture shape, centering and overscan.",
            "Lines should be straight. Opposite edges should show similar amounts of red.",
            "Check picture size and position. Some cropping is normal on a television."),
    Pattern("Geometry", "Monoscope", monoscope,
            "Check aspect ratio and beam alignment.",
            "The red box should be square. Circles should be round. Look for color at the white cross.",
            "Check the aspect ratio. Colored outlines can indicate incorrect beam alignment."),
    Pattern("Levels", "Black Level (PLUGE)", pluge,
            "Check detail in dark scenes.",
            "The bars on each side go from 2% near the center to 4% and 8% farther out.",
            "Set Brightness so the inner bars barely show. The background should stay black."),
    Pattern("Levels", "White Level", white_level,
            "Check detail in bright scenes.",
            "The three bars are 92%, 96% and 98% white. Each should look darker than the white area.",
            "Reduce Contrast until you can see all three bars and their edges stay clear."),
    Pattern("Levels", "Gray Ramp", ramp,
            "Check shades of gray from black to white.",
            "The top should change smoothly. Look for 11 distinct steps below, with no color tint.",
            "Check Brightness and Contrast for missing steps. Check color temperature for a tint."),
    Pattern("Color", "SMPTE Color Bars", smpte,
            "Check color saturation and tint with 75% bars.",
            "Use a blue filter or blue-only mode. Four blue bars should match the strip below.",
            "Adjust Color for the outer bars. Adjust Tint for the two inner bars. Check both again."),
    Pattern("Color", "Color Purity", purity,
            "Check for uneven color across the screen.",
            "Use Left or Right to check white, red, green and blue. Each color should look uniform.",
            "If you see patches, move nearby magnets or speakers away from the television.",
            ("White", "Red", "Green", "Blue")),
    Pattern("Detail", "Sharpness", sharpness,
            "Check for blur and bright outlines.",
            "Black lines should have clear edges. Look for bright outlines along the bricks.",
            "Reduce Sharpness until the outlines disappear. Keep the fine lines distinct."),
    Pattern("Detail", "Fine Detail", fine,
            "Compare flicker filter settings for menus.",
            "Use Left or Right to change the filter. The lower lines should soften more than the upper lines.",
            "Set Flicker Filter in TV Setup for menus. This preview does not change video playback.",
            ("Off", "Light", "Normal")),
)


class PatternsScreen(Screen):
    name = "TEST PATTERNS"
    has_help_line = True

    def __init__(self, app):
        super().__init__(app)
        self.focus = self.top = 0
        self.rows = []
        group = None
        for pattern in PATTERNS:
            if group != pattern.group:
                group = pattern.group
                self.rows.append(("head", group, group, ""))
            self.rows.append(("action", pattern.name, pattern.name, draw.CHEVRON))

    def handle(self, a):
        if a in (inputs.UP, inputs.DOWN):
            step = 1 if a == inputs.DOWN else -1
            self.focus = max(0, min(len(PATTERNS) - 1, self.focus + step))
        elif a == inputs.OK:
            self.app.push(PatternScreen(self.app, PATTERNS[self.focus]))
        elif a == inputs.BACK:
            self.app.pop()
        elif a == inputs.QUIT:
            self.app.quit()

    def update(self):
        return False

    def draw(self, s):
        draw.background(s)
        self.topbar(s, "Test Patterns")
        x, w, y0, y1 = listlayout.area(self)
        line = tokens.TYPE["small"][2]
        self.top = draw.list_rows(s, self.rows, self.focus, x, y0, y1 - line, w, self.top)
        pattern = PATTERNS[self.focus]
        draw.text(s, pattern.purpose, "small", C["text"], x, y1, w=w)
        draw.text(s, pattern.controls(self.ok_word), "small", C["text2"], x, y1 + line, w=w)


class PatternScreen(Screen):
    """Keep the unfiltered image separate from the help panel and the filter preview."""
    name = "TEST PATTERN"
    no_saver = True

    def __init__(self, app, pattern):
        super().__init__(app)
        self.pattern = pattern
        self.variant = 0
        self.help_open = False
        self.label_until = 0.0
        self.image = draw.opaque_surface((W, H))
        pattern.render(self.image, self.variant)

    @property
    def filter_override(self):
        return self.pattern.variants[self.variant].lower() if self.pattern.previews_filter else "off"

    def handle(self, a):
        if a == inputs.QUIT:
            self.app.quit()
        elif a == inputs.OK or (a == inputs.BACK and self.help_open):
            self.help_open = not self.help_open
            self.label_until = 0.0
        elif a == inputs.BACK:
            self.app.pop()
        elif not self.help_open and a in (inputs.LEFT, inputs.RIGHT) and self.pattern.variants:
            step = 1 if a == inputs.RIGHT else -1
            self.variant = (self.variant + step) % len(self.pattern.variants)
            if self.pattern.previews_filter:
                self.label_until = time.monotonic() + LABEL_S
            else:
                self.pattern.render(self.image, self.variant)

    def update(self):
        if self.label_until and time.monotonic() >= self.label_until:
            self.label_until = 0.0
            return True
        return False

    def draw(self, s):
        s.blit(self.image, (0, 0))
        # Column 640 is spare in the 641-wide display mode. Do not stretch the chart.
        if s.get_width() > W:
            s.blit(self.image, (W, 0), (W - 1, 0, 1, H))
        if self.help_open:
            self._help(s)
        elif self.label_until:
            label = "Flicker Filter   " + self.pattern.variants[self.variant]
            w = draw.width(label, "label") + 2 * tokens.INSET
            # The gap between the horizontal and vertical lines is 48 pixels high.
            x, y = (W - w) // 2, (H - tokens.CTRL_H) // 2
            draw.panel_fill(s, (x, y, w, tokens.CTRL_H))
            draw.text(s, label, "label", C["text"], x, y + tokens.PANEL_PAD, w=w, align="center")

    def _help(self, s):
        sf, pattern = self.safe, self.pattern
        x, w = sf["left"], W - sf["left"] - sf["right"]
        h = 296
        y = draw.even(sf["top"] + (H - sf["top"] - sf["bottom"] - h) // 2)
        draw.scrim(s)
        draw.panel_fill(s, (x, y, w, h))
        x, w = x + tokens.INSET, w - 2 * tokens.INSET
        title = pattern.name
        if pattern.variants:
            title += "   •   " + pattern.variants[self.variant]
        draw.text(s, title, "heading", C["text"], x, y + 16, w=w)
        draw.text(s, pattern.purpose, "small", C["text2"], x, y + 44, w=w)
        for offset, heading, body in ((80, "What to look for", pattern.expected),
                                      (164, "What to do", pattern.adjustment)):
            draw.text(s, heading, "tag", C["text2"], x, y + offset, w=w)
            draw.paragraph(s, body, "small", C["text"], x, y + offset + 24, w, 2)
        self.hintbar(s, [(self.ok_word, "Close"), ("B", "Back")],
                     bounds=(x, y + h - 40, w), essential=True)
