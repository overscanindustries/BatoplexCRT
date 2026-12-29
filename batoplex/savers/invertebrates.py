"""Small freshwater animals for the Classic tank. All coordinates use the 320 × 240 canvas."""
import math
import random

import pygame

from . import sheet
from .planted import AIR_X, current

CHERRY = {"sprite": "classic_cherry", "r": (241, 62, 56), "h": (253, 192, 135),
          "legs": (247, 166, 124, 215), "feelers": (235, 175, 144, 166)}
BLUE = {"sprite": "classic_blue", "r": (28, 143, 242), "h": (169, 236, 252),
        "legs": (127, 201, 235, 210), "feelers": (144, 208, 236, 166)}


def shrimp_frames(palette, escape=False):
    """Keep the shell and eye steady while the legs pick and the tail folds underneath."""
    cells = sheet(palette["sprite"], 1)
    body = cells[0] if cells else pygame.Surface((26, 12), pygame.SRCALPHA)
    # Centre the tail joint on the rotation axis. Overlap the abdomen by one column.
    tail = pygame.Surface((24, 24), pygame.SRCALPHA)
    tail.blit(body, (3, 9), (0, 0, 10, 12))
    frames = []
    for i in range(12):
        s = pygame.Surface((41, 23), pygame.SRCALPHA)
        phase = math.tau * i / 12
        curl = math.sin(math.pi * min(1, i / 7)) if escape else 0
        for leg in range(5):
            x = 13 + leg * 2
            stride = phase + leg * 1.7
            lift = 3 * curl if escape else (3 if leg >= 3 else 1.5) * max(0, math.cos(stride))
            toe = (x + round(2 * math.sin(stride)), 21 - round(lift))
            pygame.draw.aalines(s, palette["legs"], False, [(x, 14), (x + 1.5, 17), toe])
        for sign in (-1, 1):
            h = 6 + sign * 2.5 + 1.3 * math.cos(phase + sign)
            tip = h + 2 + 1.7 * math.sin(phase + sign)
            pygame.draw.aalines(s, palette["feelers"], False,
                                [(22, 12), (26, 6 + h / 2), (31, h), (36 - sign * 2, tip)])
        if curl > 0.01:
            folded = pygame.transform.rotate(tail, 94 * curl)
            s.blit(folded, folded.get_rect(center=(9, 11)))
            # Keep the curved back at the joint when the tail is tucked under it.
            s.blit(body, (7, 8), (7, 0, 19, 12))
        else:
            s.blit(body, (0, 8))
        frames.append(s)
    return {1: frames, -1: [pygame.transform.flip(s, True, False) for s in frames]}


class Shrimp:
    """Graze on the gravel. A rapid tail flick carries the shrimp away from a low fish."""

    def __init__(self, x, lo, hi, face, rng):
        self.x, self.lo, self.hi = x, lo, hi
        self.face = face
        self.target = x + 20 * face
        self.rest = self.escape = self.cooldown = self.height = 0.0
        self.rng = rng
        self.phase = rng.random() * 12
        self.turn = 0.0
        self.nibble = 0.0

    def step(self, dt, bed, fish, flakes, neighbour):
        self.cooldown -= dt
        self.nibble = max(0, self.nibble - dt)
        self.phase += dt * (15 if self.nibble else 9 if self.rest <= 0 else 4)
        if self.escape > 0:
            self.escape = max(0, self.escape - dt)
            u = self.escape / 0.85
            # A short thrust followed by a longer glide. Both endpoints have zero speed.
            self.x = self.target + self.face * 22 * u ** 4 * (5 - 4 * u)
            arc = min((1 - u) / 0.32, u / 0.68)
            self.height = 12 * arc * arc * (3 - 2 * arc)
            return
        if self.turn > 0:
            self.turn = max(0, self.turn - dt)
            if not self.turn:
                self.face *= -1
            return
        if (self.cooldown <= 0 and self.lo <= self.x - self.face * 22 <= self.hi
                and abs(self.x - self.face * 22 - neighbour.x) > 24
                and any(f.y > bed - 16 and 0 < (f.x - self.x) * self.face < 22 for f in fish)):
            self.target = self.x - self.face * 22
            self.escape, self.cooldown, self.rest = 0.85, 7, 1.2
            return
        if neighbour.escape and abs(self.x - neighbour.target) < 26:
            return
        if self.rest > 0:
            self.rest -= dt
            return
        # Approach food with the mouth. The two foragers can meet at a flake.
        meal = min((fl for fl in flakes if fl[1] >= bed - 2 and self.lo <= fl[0] <= self.hi),
                   key=lambda fl: abs(fl[0] - self.x), default=None)
        if meal is not None:
            dx = meal[0] - self.x
            if dx * self.face < 0:
                self.turn = 0.45
                return
            if abs(dx) <= 11:
                flakes.remove(meal)
                self.rest, self.target = 2, self.x
                self.nibble = 1.8
                return
            self.target = meal[0] - math.copysign(7, dx)
        dx = self.target - self.x
        if abs(dx) < 0.5:
            self.target = self.rng.uniform(self.lo, self.hi)
            self.rest = self.rng.uniform(2, 6)
            return
        if dx * self.face < 0:
            self.turn = 0.45
            return
        if 0 < (neighbour.x - self.x) * self.face <= 21:
            # Pause antenna to antenna, then leave space for the other forager.
            self.target = max(self.lo, min(self.hi, self.x - self.face * 29))
            self.rest = 1.2
            self.turn = 0.45
            return
        self.x += self.face * min(abs(dx), dt * (9 if meal else 3.5))

    def draw(self, c, bed, frames, kicks):
        face = self.face
        if 0 < self.turn < 0.225:
            face = -face
        if self.escape:
            frame = kicks[face][round(11 * (1 - self.escape / 0.85))]
        else:
            frame = frames[face][int(self.phase) % 12]
        if self.turn:
            width = round(11 + 30 * abs(math.cos(math.pi * self.turn / 0.45)))
            frame = pygame.transform.scale(frame, (width, 23))
        anchor = round(frame.get_width() * (13 if face > 0 else 22) / 36)
        x = round(self.x)
        radius = 9 - round(self.height * 0.35)
        pygame.draw.ellipse(c, (45, 32, 40), (x - radius, bed + 6, radius * 2, 3))
        y = bed - 14 - round(self.height)
        c.blit(frame, (x - anchor, y))
        if self.nibble:
            # Carry the flake up from the gravel to the mouth.
            y += 13 + round(5 * max(0, (self.nibble - 1.3) * 2) + math.sin(self.phase * 2))
            c.fill((240, 180, 88), (x + face * 10, y, 1 + int(self.nibble), 2))


def mystery_shell():
    """A golden mystery snail, viewed from the side. Each whorl overlaps the previous one."""
    s = pygame.Surface((26, 23), pygame.SRCALPHA)
    for x, y, w, h in [(1, 1, 6, 5), (1, 3, 12, 8), (2, 5, 17, 13), (5, 4, 20, 18)]:
        pygame.draw.ellipse(s, (81, 42, 28), (x, y, w, h))
        pygame.draw.ellipse(s, (174, 90, 25), (x + 1, y + 1, w - 2, h - 2))
        pygame.draw.ellipse(s, (223, 149, 39), (x + 1, y + 1, w - 3, h * 2 // 3))
        pygame.draw.ellipse(s, (239, 192, 75), (x + 2, y + 1, w // 2, h // 3))
    for dx in (0, 4, 8):
        pygame.draw.lines(s, (198, 119, 34), False,
                          [(11 + dx, 6), (9 + dx, 10), (9 + dx, 15), (11 + dx, 19)])
    s.fill((246, 218, 139), (12, 6, 5, 1))
    s.fill((247, 229, 170), (10, 7, 3, 2))
    return s


class MysterySnail:
    """Crawl between the air stone and the plants. Keep the foot on the gravel."""

    def __init__(self):
        shells = sheet("classic_shell", 1)
        self.shell = shells[0] if shells else mystery_shell()
        feet = sheet("classic_foot", 1)
        self.feet = [pygame.transform.scale(feet[0], (width, 11)) for width in range(28, 35)] if feet else []
        self.canvas = pygame.Surface((49, 34), pygame.SRCALPHA)
        self.step(0)

    def step(self, t):
        self.angle = t * 0.035 - 0.55
        self.x = 134 + 18 * math.sin(self.angle)

    def draw(self, c, bed, t):
        # Slow down at each end, retract the foot and feelers, then extend them again.
        angle, x = self.angle, round(self.x)
        reach = min(1, abs(math.cos(angle)) * 5)
        s = self.canvas
        s.fill((0, 0, 0, 0))
        # Lower the snout for a few bites, then draw back under the shell.
        grazing = max(0, math.sin(t * 0.44)) ** 3
        reach *= 1 - 0.52 * max(0, math.sin(t * 0.159)) ** 16
        head = 26 + round(6 * reach)
        bite = round(grazing * (2 + math.sin(t * 4)))
        if self.feet:
            s.blit(self.feet[head - 26], (3, 22))
        else:
            pygame.draw.ellipse(s, (200, 163, 103), (4, 25, head - 1, 8))
        pygame.draw.ellipse(s, (194, 132, 76), (head - 2, 24 + bite, 6, 4))
        pygame.draw.ellipse(s, (234, 189, 119), (head - 2, 24 + bite, 5, 3))
        # A short siphon curves back over the shell. The two tentacles probe ahead.
        pygame.draw.lines(s, (187, 139, 93), False,
                          [(head - 5, 23), (head - 4, 17), (head - 7, 13)], 2)
        for i in range(2):
            h = round(reach * (9 + i * 6 + 3 * math.sin(t * 1.4 + i * 2)))
            pygame.draw.aalines(s, (235, 203, 151), False,
                              [(head, 24), (head + 4, 23 - h // 2),
                               (head + 7 + i, 24 - h), (head + round((14 - 6 * i) * reach + current(t)), 19 - h)])
        s.fill((54, 38, 30), (head, 24, 2, 2))
        s.blit(self.shell, (4, 5))
        face = 1 if math.cos(angle) >= 0 else -1
        img = s if face > 0 else pygame.transform.flip(s, True, False)
        pygame.draw.ellipse(c, (45, 36, 36), (x - 15, bed + 2, 33, 5))
        if reach < 1:
            img = pygame.transform.scale(img, (round(35 + 14 * reach), 34))
        anchor = round(img.get_width() * (19 if face > 0 else 29) / 49)
        c.blit(img, (x - anchor, bed - 28))


class Grazer:
    """A small shrimp grazes on solid surfaces and swims in short arcs between them."""

    def __init__(self, sites, index, wait, rng):
        self.sites = sites
        self.index = self.dest = index
        self.rng = rng
        self.wait = wait
        self.elapsed = self.duration = 0
        self.phase = rng.uniform(0, 12)
        self.face = 1 if index == 0 else -1
        self.turn = 0
        self.shell = None
        self.requested = False
        self.climbing = False

    def _site(self, index):
        # The shell is a moving perch. Keep tracking it during both landing and takeoff.
        return self.shell if index == -1 else self.sites[index]

    def visit_shell(self):
        if self.shell is not None and self.dest != -1:
            self.requested = True

    def step(self, dt, pace):
        self.phase += dt * (12 if self.duration else 6 + 2 * math.sin(self.phase * 0.2))
        if self.turn:
            self.turn = max(0, self.turn - dt)
            if not self.turn:
                self.face *= -1
            return
        if self.duration:
            self.elapsed += dt
            if self.elapsed >= self.duration:
                self.index = self.dest
                self.duration = 0
                self.wait = self.rng.uniform(30, 45) if self.index == -1 else self.rng.uniform(4, 13)
            return
        # Keep the time on the shell independent of the Activity setting.
        self.wait -= dt / pace if self.index == -1 else dt
        if self.wait <= 0 or self.requested:
            if self.requested:
                self.dest = -1
                self.requested = False
            else:
                self.dest = self.rng.choice([i for i in range(len(self.sites)) if i != self.index])
            x, y, _ = self._site(self.index)
            tx, ty, _ = self._site(self.dest)
            if (tx - x) * self.face < 0:
                self.turn = 0.4
            self.elapsed = 0
            distance = math.hypot(tx - x, ty - y)
            self.climbing = min(self.index, self.dest) >= 0 and abs(self.dest - self.index) == 1
            self.duration = distance / 5 if self.climbing else 0.65 + distance / 33

    def pose(self):
        x, y, angle = self._site(self.index)
        if self.duration:
            tx, ty, landing = self._site(self.dest)
            u = self.elapsed / self.duration
            k = u * u * (3 - 2 * u)
            x += (tx - x) * k
            if self.climbing:
                return x, y + (ty - y) * k, angle + (landing - angle) * k
            # The rising bubbles lift a swimmer that crosses the air stone.
            lift = 13 + 12 * math.exp(-((x - AIR_X) / 14) ** 2)
            y += (ty - y) * k - lift * math.sin(math.pi * u)
            angle += (landing - angle) * k
            angle += 23 * self.face * math.sin(math.tau * u)
        else:
            angle += self.face * (3 * math.sin(self.phase * 0.6) - 3)
        return x, y, angle

    def draw(self, c, frames):
        x, y, angle = self.pose()
        face = -self.face if 0 < self.turn < 0.2 else self.face
        frame = frames[face][int(self.phase) % 12]
        if self.turn:
            width = round(11 + 30 * abs(math.cos(math.pi * self.turn / 0.4)))
            frame = pygame.transform.scale(frame, (width, 19))
        img = pygame.transform.rotate(frame, angle)
        c.blit(img, img.get_rect(center=(round(x), round(y))))


class ShrimpArt:
    """Use the same markings for walking, swimming, feeding and tail flicks."""

    def __init__(self, palette):
        self.frames = shrimp_frames(palette)
        self.kicks = shrimp_frames(palette, escape=True)
        # Centre these frames on the legs, excluding the long antennae.
        small = []
        for frame in self.frames[1]:
            sprite = pygame.Surface((41, 19), pygame.SRCALPHA)
            # Skip the empty top row so the scale keeps the bright dorsal stripe.
            crop = frame.subsurface((0, 1, 41, 22))
            sprite.blit(pygame.transform.scale(crop, (33, 19)), (8, 0))
            small.append(sprite)
        self.small = {1: small, -1: [pygame.transform.flip(s, True, False) for s in small]}


class Colony:
    """The foragers move in front of the rocks. The grazers and snail stay behind the fish."""

    def __init__(self, bed, seed, snail=True):
        self.bed = bed
        rng = random.Random(seed)
        self.shrimp = [Shrimp(82, 39, 186, 1, rng), Shrimp(238, 134, 284, -1, rng)]
        self.cherry = ShrimpArt(CHERRY)
        self.blue = ShrimpArt(BLUE)
        # Support points on the driftwood and castle in planted.garden().
        self.grazers = [
            Grazer([(47, 188, 66), (55, 172, 52), (69, 159, 38), (83, 148, 47)], 0, 4, rng),
            Grazer([(190, 194, 90), (190, 174, 70), (203, 167, 0), (222, 176, 0), (242, 173, 0)], 4, 8, rng),
        ]
        self.snail = MysterySnail() if snail else None
        self.time = self.travel = 0
        self.visit_rng = random.Random(seed)
        self.visit_at = self.visit_rng.uniform(55, 105)
        if self.snail:
            self.grazers[0].shell = (self.snail.x, self.bed - 24, 0)

    def visit_shell(self):
        self.grazers[0].visit_shell()
        self.visit_at = self.time + self.visit_rng.uniform(200, 330)

    def step(self, dt, fish, flakes, pace=1.0, night=0.0):
        self.time += dt / pace
        dt *= 1 + 0.18 * night
        self.travel += dt
        if self.snail:
            self.snail.step(self.travel)
            self.grazers[0].shell = (self.snail.x, self.bed - 24, 0)
            if self.time >= self.visit_at and not flakes:
                self.visit_shell()
        for i, shrimp in enumerate(self.shrimp):
            shrimp.step(dt, self.bed, fish, flakes, self.shrimp[1 - i])
        for grazer in self.grazers:
            grazer.step(dt, pace * (1 + 0.18 * night))

    def draw_back(self, c):
        if self.snail:
            self.snail.draw(c, self.bed, self.time)
        self.grazers[0].draw(c, self.blue.small)
        self.grazers[1].draw(c, self.cherry.small)

    def draw_front(self, c):
        self.shrimp[0].draw(c, self.bed, self.cherry.frames, self.cherry.kicks)
        self.shrimp[1].draw(c, self.bed, self.blue.frames, self.blue.kicks)
