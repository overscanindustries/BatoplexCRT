"""Pixel art for the fixed freshwater tank. Build the scenery once at native resolution."""
import math
import random

import pygame

from . import sheet

AIR_X = 101
CASTLE_X = 190


def current(t):
    """Slow changes in the flow from the air stone."""
    return math.sin(t * 0.83) + 0.4 * math.sin(t * 0.37)


def tint(rgb, factor):
    return tuple(min(235, round(v * factor)) for v in rgb)


def backdrop(w, h, surface, bed):
    """A blue backing under a broad aquarium lamp."""
    s = pygame.Surface((w, h))
    s.fill((4, 11, 19))
    for y in range(surface, bed + 12):
        t = (y - surface) / (bed - surface)
        s.fill((round(5 + 10 * (1 - t) ** 4), round(19 + 68 * (1 - t) ** 2),
                round(36 + 96 * max(0, 1 - t) ** 1.25)), (0, y, w, 1))
    # A broad, faint change in backing colour leaves the centre open.
    wash = pygame.Surface((w, 1))
    for x in range(w):
        light = math.sin(math.pi * x / w) ** 2
        wash.set_at((x, 0), (0, round(5 * light), round(10 * light)))
    s.blit(pygame.transform.scale(wash, (w, bed - surface)), (0, surface),
           special_flags=pygame.BLEND_RGB_ADD)
    # Extend the straight portions of the tube without stretching its bend.
    tube = ornament("tube", (36, 35))
    bend = bed - 35
    s.blit(pygame.transform.scale(tube.subsurface((0, 1, 5, 1)), (5, bend - surface)), (29, surface))
    s.blit(tube, (29, bend))
    s.blit(pygame.transform.scale(tube.subsurface((30, 30, 1, 5)), (AIR_X - 65, 5)), (65, bed - 5))
    return s


def gravel(w, h):
    """The transparent top edge follows the outlines of the rear stones."""
    return ornament("gravel", (w, h))


def ornament(name, size, light=(255, 255, 255), mirror=False):
    """Keep the original sheet intact when shading the back row of plants."""
    cells = sheet("classic_" + name, 1)
    if not cells:
        return pygame.Surface(size, pygame.SRCALPHA)
    sprite = pygame.transform.scale(cells[0], size)
    if mirror:
        sprite = pygame.transform.flip(sprite, True, False)
    sprite.fill(light, special_flags=pygame.BLEND_RGB_MULT)
    return sprite


def castle():
    return ornament("castle", (65, 61), (210, 212, 219))


def gate():
    """The front wall hides a passing fish except at the arch."""
    wall = castle()
    clear = (0, 0, 0, 0)
    pygame.draw.circle(wall, clear, (32, 48), 6)
    wall.fill(clear, (26, 48, 12, 13))
    return wall


def garden():
    """Return the plants in depth order. Separate leaves can sway at different rates."""
    sprites, layout = [], []

    def plant(img, x, sway=0, front=False):
        layout.append(("garden", len(sprites), x, front, sway, ""))
        sprites.append(img)

    # The tallest leaves sit against the blue backing, behind the driftwood.
    plant(ornament("grass", (82, 159), (82, 127, 139)), -19, 3)
    plant(ornament("fern", (81, 141), (122, 164, 182)), 13, 2.6)
    plant(ornament("grass", (98, 152), (99, 141, 144), True), 237, 3)
    plant(ornament("fern", (78, 114), (171, 154, 125), True), 212, 2.1)
    plant(ornament("sword", (74, 123), (164, 193, 174)), -16, 2.5)
    plant(ornament("sword", (83, 107), (142, 193, 200), True), 249, 2)
    plant(ornament("anubias", (55, 46), (156, 183, 177)), 142, 1.1)
    plant(ornament("stones", (55, 22), (168, 174, 188)), 148)
    plant(castle(), CASTLE_X)
    plant(ornament("wood", (65, 75), (195, 194, 194)), 29)
    plant(ornament("stones", (48, 20), (172, 177, 189)), 10)
    plant(ornament("anubias", (60, 54), (182, 199, 177), True), 257, 1.4)
    plant(ornament("anubias", (55, 48), (171, 189, 159)), -4, 1.3)
    plant(ornament("sword", (47, 72), (129, 180, 169), True), -23, 2, True)
    plant(ornament("sword", (42, 79), (131, 164, 152)), 299, 1.6, True)
    plant(ornament("anubias", (34, 26), (188, 183, 157), True), 51, 1, True)
    plant(ornament("anubias", (38, 28), (145, 181, 183)), 239, 1, True)
    plant(ornament("anubias", (24, 18), (161, 177, 143)), 175, 1, True)
    return sprites, layout


class AirStone:
    """A continuous stream of small bubbles. Each bubble has its own speed and phase."""

    def __init__(self, surface, bed):
        self.bottom = bed - 3
        self.travel = self.bottom - surface - 2
        self.stone = ornament("diffuser", (24, 10))
        rim = ornament("bubble", (9, 9))
        self.bubbles = {r: pygame.transform.smoothscale(rim, (2 * r + 1, 2 * r + 1))
                        for r in (1, 2, 3)}
        rng = random.Random(29)
        self.stream = [(rng.uniform(-5, 5), rng.random(), rng.uniform(27, 42), rng.random() < 0.18)
                       for _ in range(39)]

    def bubble(self, c, x, y, radius):
        c.blit(self.bubbles[radius], (x - radius, y - radius))
        c.set_at((x - radius + 1, y - radius), (163, 204, 220))

    def draw(self, c, time):
        x, y = AIR_X, self.bottom
        c.blit(self.stone, (x - 14, y - 1))
        flow = current(time)
        for dx, phase, speed, large in self.stream:
            u = (phase + time * speed / self.travel) % 1
            bx = round(x + dx + flow * 3 * u + (1 + u * 2) * math.sin(phase * 16 + time * 2 + u * 10))
            by = round(y - u * self.travel)
            # A smaller bubble catches its neighbour and merges into it.
            pair = phase < 0.13
            if pair and u < 0.48:
                gap = round((0.48 - u) * 14)
                c.set_at((bx + gap // 2, by + gap), (122, 184, 203))
            if large or (pair and u >= 0.48):
                self.bubble(c, bx, by, 2)
                if u > 0.95:
                    radius = 2 + round(140 * (u - 0.95))
                    pygame.draw.ellipse(c, (80, 145, 167), (bx - radius, y - self.travel, radius * 2, 3), 1)
            elif phase > 0.65:
                self.bubble(c, bx, by, 1)
            else:
                c.set_at((bx, by), (105, 165, 190))


# Start of the flexible tail, maximum bend (radians), and fin attachment on the art.
TAIL = {"goldfish": (0.49, 0.95), "angel": (0.64, 0.78), "discus": (0.72, 0.8),
        "betta": (0.53, 0.98), "guppy": (0.57, 1.02), "tetra": (0.58, 0.84),
        "cory": (0.58, 0.74), "pleco": (0.55, 0.74)}
FINS = {"goldfish": (14, 23, (233, 135, 53)), "angel": (13, 26, (179, 163, 154)),
        "discus": (13, 25, (84, 133, 160)), "betta": (13, 25, (184, 32, 44))}


# Lift the midtones of each species while preserving ink, eyes and pale highlights.
# Apply this once to the source views, before generating any swimming frames.
LIGHT = {
    "goldfish": (12, 12, 4), "angel": (9, 11, 13), "discus": (7, 19, 26),
    "betta": (39, 31, 25), "guppy": (10, 16, 7), "tetra": (21, 34, 27),
    "cory": (13, 16, 15), "pleco": (62, 54, 33),
}


def fish_colors(source, name):
    image = source.copy()
    lift = LIGHT[name]
    colors = {}
    for y in range(image.get_height()):
        for x in range(image.get_width()):
            color = image.get_at((x, y))
            if not color.a:
                continue
            rgb = tuple(color)[:3]
            if rgb not in colors:
                strength = min(1, max(0, (max(rgb) - 52) / 52))
                colors[rgb] = tuple(round(v + strength * gain * max(0, min(1, (239 - v) / 90)))
                                    for v, gain in zip(rgb, lift))
            image.set_at((x, y), (*colors[rgb], color.a))
    return image


def strokes(side, name):
    """Project a travelling bend along the tail. Keep the skull and trunk still."""
    w, h = side.get_size()
    start, amplitude = TAIL[name]
    hinge = round(w * start)
    frames = []
    for i in range(16):
        phase = i * math.tau / 16
        frame = pygame.Surface((w, h), pygame.SRCALPHA)
        frame.blit(side, (0, 0), (0, 0, hinge, h))
        x = float(hinge)
        for col in range(hinge, w):
            t = (col + 1 - hinge) / (w - hinge)
            angle = amplitude * math.sqrt(t) * math.sin(phase - t * 1.6)
            end = x + math.cos(angle)
            if round(end) > round(x):
                dy = round(t * t * h * 0.05 * math.sin(phase - 1.6))
                frame.blit(side, (round(x), dy), (col, 0, 1, h))
            x = end
        frames.append(frame)
    return frames


def front_strokes(front, name):
    """The outer fins sweep around their roots while the fish faces the glass."""
    # Each front view has a different silhouette. Keep the tail behind the head still.
    roots = {"angel": (17, 26, 22, 32), "discus": (16, 27, 24, 34),
             "goldfish": (19, 33, 27, 34), "betta": (23, 36, 22, 33)}
    left, right, top, bottom = roots[name]
    w = front.get_width()
    frames = []
    for lift in (0, 1, 2, 1, 0, -1, -2, -1):
        frame = front.copy()
        for x in range(w):
            distance = max(left - x, x - right)
            if distance <= 0:
                continue
            shift = round(lift * min(1, distance / 7))
            strip = (x, top, 1, bottom - top)
            frame.fill((0, 0, 0, 0), strip)
            frame.blit(front, (x, top + shift), strip)
        frames.append(frame)
    return frames


def soften_mouth(front, name):
    """Blend the mouth into the snout before making the front-facing fin frames."""
    # Mouth bounds on the native sprites. Keep the eyes and jawline intact.
    x, y, width, height = {
        "goldfish": (22, 23, 7, 4),
        "angel": (18, 24, 6, 2),
        "discus": (18, 25, 4, 1),
        "betta": (22, 24, 7, 3),
    }[name]
    for col in range(x, x + width):
        top = front.get_at((col, y - 1))
        bottom = front.get_at((col, y + height))
        for row in range(height):
            shade = top.lerp(bottom, (row + 1) / (height + 1))
            front.set_at((col, y + row), shade)
    # A short, level crease avoids a fixed facial expression at viewing distance.
    center = x + width // 2
    for col in (center - 1, center):
        point = col, y + height // 2
        front.set_at(point, front.get_at(point).lerp((20, 23, 32, 255), 0.23))


def breathing(name):
    """Only the gill cover moves. The sprite already contains the mouth and eye."""
    gx, gy = {"goldfish": (12, 20), "angel": (12, 22),
              "discus": (11, 22), "betta": (11, 21)}[name]
    color = tint(FINS[name][2], 0.51)
    frames = []
    for gap in (0, 0, 1, 2, 2, 1):
        s = pygame.Surface((16, 10), pygame.SRCALPHA)
        if gap:
            pygame.draw.lines(s, (*color, 150), False,
                              [(gx, gy - 18), (gx + gap, gy - 15), (gx - 1, gy - 13)], gap)
        frames.append(s)
    return {-1: frames, 1: [pygame.transform.flip(f, True, False) for f in frames]}


def fins(name):
    """Small translucent pectoral fins. They fan the water even during a glide."""
    if name not in FINS:
        return None
    _, _, color = FINS[name]
    frames = []
    for i in range(10):
        phase = i * math.tau / 10
        fin = pygame.Surface((12, 12), pygame.SRCALPHA)
        x = round(7 + 3 * math.sin(phase))
        y = round(5 + 2 * math.cos(phase))
        pygame.draw.polygon(fin, (*tint(color, 0.65), 175), [(0, 3), (x, y - 2),
                                                             (x + 1, y + 1), (x - 2, y + 4)])
        for j in range(3):
            pygame.draw.line(fin, (*tint(color, 1.28), 150), (0, 3), (x - j, y - 1 + j * 2))
        frames.append(fin)
    return {-1: frames, 1: [pygame.transform.flip(f, True, False) for f in frames]}
