"""Original station bitmaps. Each hex pair describes one scanline, with the low bit at right.

Capitals occupy 11 rows. Lowercase letters can descend two more rows. The fixed
digit advances keep the clock still. Use Liberation Sans for names outside this set.
"""
from functools import lru_cache

import pygame

from .. import draw, fonts
from ..tokens import WEATHER as W

# The baseline is row ten. Leading zero rows give the lowercase x-height.
ROWS = {
    "A": "1c36636363637f63636363", "B": "7c666363667c666363667c",
    "C": "1e3361606060606061331e", "D": "786c666363636363666c78",
    "E": "7e606060607c606060607e", "F": "7e606060607c6060606060",
    "G": "1e3361606067676363331e", "H": "63636363637f6363636363",
    "I": "0f0606060606060606060f", "J": "1f0606060606060666663c",
    "K": "63666c7870786c66666363", "L": "303030303030303030303f",
    "M": "63777f6b6b636363636363", "N": "6373737b6b6b6f67676363",
    "O": "1c3663636363636363361c", "P": "7c666363667c6060606060",
    "Q": "1c366363636363636b361e03", "R": "7c666363667c6c66666363",
    "S": "3e636060301e030303633e", "T": "ff18181818181818181818",
    "U": "636363636363636363361c", "V": "63636363633636361c1c08",
    "W": "63636363636b6b6b7f7763", "X": "636336361c081c36366363",
    "Y": "636336361c0c0c0c0c0c0c", "Z": "7f0303060c18306060607f",
    "a": "0000001e33031f3333371b", "b": "3030303c3633333333363c",
    "c": "0000001e3330303030331e", "d": "0303030f1b333333331b0f",
    "e": "0000001e33333f3030331e", "f": "070c0c1f0c0c0c0c0c0c0c",
    "g": "0000001f33333333331f03331e", "h": "3030303e33333333333333",
    "i": "0303000303030303030303", "j": "0303000303030303030303061c",
    "k": "30303033363c383c363333", "l": "0303030303030303030303",
    "m": "000000767f6b6b6b6b6363", "n": "0000003e33333333333333",
    "o": "0000001e3333333333331e", "p": "0000003c36333333363c303030",
    "q": "0000000f1b3333331b0f030303", "r": "0000001b1e181818181818",
    "s": "0000001e33301c0703331e", "t": "000c0c1f0c0c0c0c0c0c07",
    "u": "000000333333333333331f", "v": "000000333333331e1e0c0c",
    "w": "00000063636b6b6b7f3614", "x": "00000033331e0c0c1e3333",
    "y": "00000033333333331b0f03061c", "z": "0000003f03060c1830303f",
    "0": "1c3663636363636363361c", "1": "0c1c3c0c0c0c0c0c0c0c3f",
    "2": "3e630303060c183060607f", "3": "3e630303061c060303633e",
    "4": "060e1e366666667f060606", "5": "7f6060607c66030303663c",
    "6": "1e3360607c66636363663c", "7": "7f030306060c0c18183030",
    "8": "3e636363363e636363633e", "9": "1e33636363331f0303663c",
    "↑": "081c3e7f1c1c1c1c1c1c1c", "↓": "1c1c1c1c1c1c1c7f3e1c08",
    " ": "00", ".": "0000000000000000000303", ",": "00000000000000000003030604",
    ":": "0000000303000000030300", "-": "00000000001f1f00000000",
    "°": "0e1111110e", "%": "316a6a340408102b565646",
    "/": "0101030206040c08181010", "'": "030306", "…": "0000000000000000004949",
    "&": "386c6c6c38183b6e66663b", "+": "0000000c0c3f3f0c0c0000",
}
GLYPHS = {char: bytes.fromhex(rows) for char, rows in ROWS.items()}
ADVANCE = {c: (5 if c == " " else 8 if c.isdigit() else max(rows).bit_length()+1)
           for c, rows in GLYPHS.items()}


def measure(value, size, aspect=1.02):
    if not all(c in ADVANCE for c in value):
        return round(fonts.get("weather", size).size(value)[0] * aspect)
    return round(sum(ADVANCE[c] for c in value) * size * aspect / 14)


@lru_cache(maxsize=256)
def _glyph(char, color):
    glyph = pygame.Surface((ADVANCE[char], 13), pygame.SRCALPHA)
    for y, row in enumerate(GLYPHS[char]):
        for i in range(row.bit_length()):
            if row & (1 << i):
                glyph.set_at((ADVANCE[char]-2-i, y), color)
    return glyph


def _ink(value, size, width, color, aspect):
    if not all(c in GLYPHS for c in value):
        font = fonts.get("weather", size)
        value = draw.ellipsize(font, value, int(width / aspect))
        ink = font.render(value, True, color)
        return pygame.transform.smoothscale(ink, (min(width, round(ink.get_width()*aspect)),
                                                 ink.get_height())), ink.get_height()//2
    if measure(value, size, aspect) > width * 1.22 and not value.rstrip("°").lstrip("-").isdigit():
        while value and measure(value + "…", size, aspect) > width:
            value = value[:-1]
        value += "…"
    # Expand before filtering to retain the square shoulders and rounded corners.
    w = sum(ADVANCE[c] for c in value)
    mask = pygame.Surface((w, 13), pygame.SRCALPHA)
    mask.fill((*color, 0))
    x = 0
    for char in value:
        mask.blit(_glyph(char, color), (x, 0))
        x += ADVANCE[char]
    dest = min(width, measure(value, size, aspect)), round(size * 13 / 14)
    enlarged = pygame.transform.scale(pygame.transform.scale2x(mask), (w*4, 52))
    # Narrow the stems by one quarter of a source pixel for the small interlaced display.
    enlarged.blit(enlarged.copy(), (-1, 0), special_flags=pygame.BLEND_RGBA_MIN)
    return pygame.transform.smoothscale(enlarged, dest), round(size * 5.5 / 14)


@lru_cache(maxsize=96)
def _line(value, size, width, color, aspect):
    # Reuse the antialiased alpha mask instead of shaping every line twice.
    ink, above = _ink(value, size, width, color, aspect)
    shadow = ink.copy()
    shadow.fill(W["shadow"], special_flags=pygame.BLEND_RGB_MIN)
    return ink, shadow, above


def text(s, value, size, x, cy, width, color=W["white"], align="left", aspect=1.02, *, fit=False):
    """Keep the baseline fixed when a descender enters or leaves the clock or observation line."""
    if not value or width < 6:
        return
    # Measurements and short labels must retain their units and final digits.
    if fit:
        aspect = min(aspect, (width-4) / max(1, measure(str(value), size, 1)))
    ink, shadow, above = _line(str(value), size, width-4, color, aspect)
    if align == "center":
        x -= (ink.get_width()+4)//2
    elif align == "right":
        x -= ink.get_width()+4
    y = draw.even(cy - above)
    s.blit(shadow, (x + 2, y + 2))
    s.blit(shadow, (x + 3, y + 4 if size >= 22 else y + 2))
    s.blit(ink, (x, y))
