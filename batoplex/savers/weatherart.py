"""Station graphics for the Weather screensaver."""
import math
import os
from functools import lru_cache

import pygame

from .. import config, draw, tokens
from ..tokens import WEATHER as W
from .weatherfont import text

WHITE, GOLD, SHADOW = W["white"], W["yellow"], W["shadow"]


def mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def gradient(s, rect, colors, slant=0):
    for dy in range(0, rect.h, 2):
        t = dy / max(1, rect.h - 2)
        s.fill(mix(*colors, t), (rect.x, rect.y + dy, rect.w - int(slant * t), 2))


def frame(header, panel, footer, logo):
    """Extend the background into the margins on all four sides of the orbit."""
    pad = W["orbit"]
    s = pygame.Surface((tokens.MODE_W + 2 * pad, tokens.MODE_H + 2 * pad))
    gradient(s, s.get_rect(), W["sky"])
    tab = pygame.Rect(0, header.y-2, header.right - 98, header.h+2)
    gradient(s, tab, W["gold"], 48)
    gradient(s, pygame.Rect(0, panel.y, s.get_width(), panel.h), W["sides"])
    rim = W["bevel"]
    for i in range(0, rim, 2):
        color = mix(W["rim"], W["panel"][0], i / rim)
        pygame.draw.rect(s, color, panel.inflate(-2*i, -2*i), 2)
    gradient(s, panel.inflate(-2*rim, -2*rim), W["panel"])
    s.fill(SHADOW, (0, footer.y, s.get_width(), 2))
    s.fill(W["silver"], (0, footer.y + 2, s.get_width(), 2))
    gradient(s, pygame.Rect(0, footer.y + 4, s.get_width(), s.get_height() - footer.y - 4), W["band"])
    station(s, logo)
    return s


@lru_cache(maxsize=1)
def _logo(size):
    source = pygame.image.load(os.path.join(config.APP_DIR, "art", "saver", "weather-logo.jpeg"))
    # Fit the silver bezel in the header. Clip the dark corners outside its rim.
    bezel = source.subsurface((17, 125, 990, 774))
    badge = pygame.Surface(size, pygame.SRCALPHA)
    pygame.draw.rect(badge, WHITE, badge.get_rect(), border_radius=W["logo_radius"])
    badge.blit(pygame.transform.smoothscale(bezel, size), (0, 0), special_flags=pygame.BLEND_RGB_MULT)
    return badge


def station(s, rect):
    pygame.draw.rect(s, SHADOW, rect.move(4, 4), border_radius=W["logo_radius"])
    s.blit(_logo(rect.size), rect)


def card(s, rect):
    """Three independent gradient panels on the extended forecast."""
    pygame.draw.rect(s, SHADOW, rect)
    pygame.draw.rect(s, W["silver"], rect.inflate(-4, -4), 2)
    r = rect.inflate(-12, -12)
    top, center, bottom = W["cards"]
    split = draw.even(r.h*.65)
    gradient(s, pygame.Rect(r.x, r.y, r.w, split), (top, center))
    gradient(s, pygame.Rect(r.x, r.y+split, r.w, r.h-split), (center, bottom))


def shield(s, r, route):
    """US interstate marker. The number comes from the road geometry."""
    x, y = r.topleft
    points = [(0, 2), (7, 4), (16, 0), (24, 4), (32, 2), (32, 14), (28, 22),
              (16, 28), (4, 22), (0, 14)]
    path = [(x+a, y+b) for a, b in points]
    pygame.draw.polygon(s, W["blue"], path)
    pygame.draw.polygon(s, W["red"], path[:5]+[(x+32, y+8), (x, y+8)])
    pygame.draw.lines(s, W["silver"], True, path, 2)
    text(s, str(route), 14, x+16, y+16, 28, WHITE, "center", 1)


@lru_cache(maxsize=2)
def _disc(lit):
    """Paint the two hemispheres with concentric shading and low-contrast lunar seas."""
    disc = pygame.Surface((96, 96), pygame.SRCALPHA)
    palette = W["lunar"] if lit else W["earthshine"]
    pygame.draw.circle(disc, SHADOW, (51, 51), 44)
    pygame.draw.circle(disc, SHADOW, (45, 45), 45)
    pygame.draw.circle(disc, mix(*palette, .92), (45, 45), 43)
    for r in range(41, 0, -2):
        shift = (41-r)//4
        pygame.draw.circle(disc, mix(*palette, .96-.42*(r/41)**2), (45-shift, 45-shift), r)
    # Soften the edges of the markings before cutting out the phases.
    for x, y, w, h in ((12, 19, 28, 22), (8, 32, 15, 23), (17, 42, 13, 8),
                       (40, 17, 17, 15), (50, 27, 20, 16), (63, 41, 13, 14),
                       (28, 52, 17, 12), (24, 61, 7, 6)):
        pygame.draw.ellipse(disc, mix(*palette, .72), (x, y, w, h))
        pygame.draw.ellipse(disc, mix(*palette, .61), (x+2, y+1, w-4, h-3))
    return pygame.transform.smoothscale(pygame.transform.smoothscale(disc, (48, 48)), disc.get_size())


@lru_cache(maxsize=8)
def lunar(phase, southern):
    """Reverse the illuminated side of each quarter in the southern hemisphere."""
    if phase in ("Full", "New"):
        return _disc(phase == "Full")
    disc = _disc(False).copy()
    x = 0 if (phase == "Last") ^ southern else 45
    disc.blit(_disc(True), (x, 0), (x, 0, 45, 90))
    return disc


# The station changes seven palette entries while the artwork stays in place.
ANIMATED = frozenset(("sunny", "partly", "rain", "drizzle", "heavy", "showers", "sleet", "storm"))


def icon(kind, phase, size=(144, 104)):
    return _sprite(kind, phase % 7 if kind in ANIMATED else 0, size)


def _cloud(s, lobes, dark=False):
    """Outline the complete cloud before adding the scalloped highlights."""
    shade, middle, light = W["cloud"]
    if dark:
        middle, light = mix(shade, middle, .42), middle
    for lobe in lobes:
        pygame.draw.ellipse(s, SHADOW, pygame.Rect(lobe).inflate(6, 6).move(0, 1))
    for lobe in lobes:
        pygame.draw.ellipse(s, shade, lobe)
    for lobe in lobes:
        r = pygame.Rect(lobe)
        pygame.draw.ellipse(s, light, r)
        pygame.draw.ellipse(s, middle, (r.x+4, r.y+4, r.w-4, r.h-4))


def _rain(s, kind, phase):
    # The cloud covers the tops. Each color moves down exactly one band per step.
    start, width, gap, lanes = {
        "rain": (24, 17, 2, 3), "heavy": (18, 17, 2, 4), "storm": (10, 15, 2, 3),
        "showers": (23, 16, 16, 2), "drizzle": (24, 10, 12, 3), "sleet": (59, 13, 6, 2),
    }[kind]
    for lane in range(lanes):
        x = start + lane*(width+gap)
        for row in range(42):
            left = x + round((41-row)*.78)
            s.fill(SHADOW, (left-3, 59+row, width+6, 1))
            if row < 38:
                s.fill(W["rain"][((row-10)//4-phase) % 7], (left, 59+row, width, 1))


def _sun(s, x, y, radius, phase):
    amber, gold, light = W["sun"]
    rays = mix(amber, gold, (1, .88, .6, .28, .08, .34, .72)[phase])
    points = []
    for i in range(32):
        a = i*math.pi/16
        r = radius*(1.12 if i % 2 else 1.54)
        points.append((round(x+math.cos(a)*r), round(y+math.sin(a)*r)))
    pygame.draw.polygon(s, rays, points)
    pygame.draw.lines(s, SHADOW, True, points, 3)
    pygame.draw.circle(s, SHADOW, (x, y), radius+2)
    pygame.draw.circle(s, mix(amber, gold, .54), (x, y), radius)
    pygame.draw.circle(s, gold, (x-3, y-3), radius-3)
    pygame.draw.ellipse(s, light, (x-radius*.72, y-radius*.71, radius*.83, radius*.56))


def _moon(s):
    disc = lunar("Full", False)
    pygame.draw.circle(s, SHADOW, (75, 48), 47)
    s.blit(disc, (28, 2))
    pygame.draw.circle(s, (0, 0, 0, 0), (44, 47), 46)
    for x, y, r in ((30, 24, 8), (116, 14, 7), (116, 81, 6), (58, 60, 5)):
        path = [(x, y-r), (x+2, y-2), (x+r, y), (x+2, y+2),
                (x, y+r), (x-2, y+2), (x-r, y), (x-2, y-2)]
        pygame.draw.polygon(s, WHITE, path)


def _fog(s, compact):
    """The 1993 symbol includes its own gold label, even below the condition text."""
    dim, mist, light = W["fog"]
    # Both lamps illuminate one bank of gray mist. The map fills a wider box.
    span = 20 if compact else 16
    for radius, alpha in ((38, 72), (34, 150), (30, 220), (26, 255)):
        r = pygame.Rect(0, 0, 2*(span+radius), radius+26)
        r.center = 72, 32
        pygame.draw.rect(s, (*dim, alpha), r, border_radius=32)
    for radius, intensity in ((24, .16), (20, .28), (16, .40), (12, .58), (8, .78)):
        r = pygame.Rect(0, 0, 2*radius, radius*3//2)
        if compact:
            r.inflate_ip(14, 6)
        color = mix(dim, mist, intensity)
        for x in (72-span, 72+span):
            r.center = x, 28
            pygame.draw.ellipse(s, color, r)
    for x in (72-span, 72+span):
        pygame.draw.ellipse(s, light, (x-5, 24, 10, 8))
    size, aspect = (46, 1.24) if compact else (40, 1.06)
    for dx, dy in ((-3, 0), (3, 0), (0, -3), (0, 3)):
        text(s, "fog", size, 76+dx, 60+dy, 118, SHADOW, "center", aspect)
    text(s, "fog", size, 76, 60, 118, GOLD, "center", aspect)


def _flake(s, x, y):
    for color, width in ((SHADOW, 10), (W["rain"][2], 7), (WHITE, 4)):
        for i in range(6):
            a = i*math.pi/3
            dx, dy = math.sin(a), math.cos(a)
            pygame.draw.line(s, color, (x, y), (x+dx*23, y+dy*23), width)
            for sign in (-1, 1):
                pygame.draw.line(s, color, (x+dx*12, y+dy*12),
                                 (x+dx*17+sign*dy*6, y+dy*17-sign*dx*6), width)


@lru_cache(maxsize=128)
def _sprite(kind, phase, size):
    s = pygame.Surface((144, 104), pygame.SRCALPHA)
    if kind == "sunny":
        _sun(s, 72, 52, 32, phase)
    elif kind == "clear":
        _moon(s)
    elif kind in ("fog", "fog_map"):
        _fog(s, kind == "fog_map")
    elif kind in ("partly", "partly_night"):
        if kind == "partly":
            _sun(s, 99, 42, 26, phase)
        else:
            night = pygame.Surface(s.get_size(), pygame.SRCALPHA)
            _moon(night)
            s.blit(pygame.transform.smoothscale(night, (106, 78)), (34, 0))
        _cloud(s, [(11, 37, 86, 47), (50, 48, 57, 36), (4, 67, 69, 21),
                   (38, 58, 42, 30), (69, 70, 48, 20)])
    else:
        if kind in ANIMATED:
            _rain(s, kind, phase)
        cloud = [(61, 5, 54, 65), (24, 33, 70, 35), (10, 54, 74, 16),
                 (41, 43, 49, 27), (79, 53, 55, 20)]
        if kind == "cloudy":
            cloud = [(x, y+12, w, h) for x, y, w, h in cloud]
        elif kind == "showers":
            cloud = [(55, 7, 35, 56), (22, 28, 102, 40), (8, 52, 79, 17),
                     (39, 41, 54, 28), (77, 54, 55, 19)]
        elif kind == "storm":
            cloud = [(54, 3, 54, 61), (21, 29, 66, 33), (10, 50, 78, 16), (36, 38, 49, 27)]
        _cloud(s, cloud, kind in ("heavy", "storm"))
        if kind == "storm":
            bolt = [(91, 61), (111, 61), (103, 75), (110, 75), (87, 102), (91, 81), (83, 81)]
            pygame.draw.polygon(s, W["sun"][2 if phase == 1 else 1], bolt)
            pygame.draw.lines(s, SHADOW, True, bolt, 3)
            _cloud(s, [(81, 23, 24, 40), (60, 40, 68, 26), (49, 54, 57, 15), (97, 53, 40, 17)])
        if kind in ("snow", "sleet"):
            _flake(s, 44, 75)
    return pygame.transform.smoothscale(s.premul_alpha(), size)
