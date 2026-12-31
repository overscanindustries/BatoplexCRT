"""Screensaver. Not a screen: the app draws it over an
unchanged stack, so loaders, theme music and server joins go on under it.

The host loads the options for each screen saver and the posters for Bounce.
Each screen saver draws its own content.

Black background, no frame; nothing stays in one place for long (CRT burn-in). Motion runs on
the frame clock (anim.now), so a late field does not slow it.
"""
import random
import threading
import time

import pygame

from . import anim, config, draw, log, saveropts
from .tokens import C

L = log.get("saver")

BLACK = (0, 0, 0)
RELOAD_S = 30 * 60
BLANK_S = 0.5             # Shuffle: 30 fields of black between two savers
NAME_MAX_W = 360
SAVERS = saveropts.SAVERS
TYPES = tuple(SAVERS)


class RainSaver:
    """Digital Rain (rain.py) behind the saver interface."""
    prefiltered = True

    def __init__(self, host, opts):
        from .rain import Rain
        self.host = host
        self.rain = Rain(host.filter_mode(), host.rng, size=opts["size"], color=opts["color"],
                         speed=opts["speed"], density=opts["density"], glyphs=opts["glyphs"])

    def update(self, t, now):
        self.rain.set_mode(self.host.filter_mode())
        return self.rain.step(t / 1000.0)

    def draw(self, s):
        s.blit(self.rain.surface, (0, 0))


class Screensaver:
    def __init__(self, app, clock=time.monotonic, rng=random, ms=anim.now, kind=None,
                 inset=False, preview=False):
        """kind: the type to show in a preview. inset: the small settings preview.
        preview: the full-screen Preview (a saver can then answer LB / RB: rare()).
        Shuffle: the host shows one saver of the marked set and changes it
        each Change Every minutes; self.setting is "shuffle", self.type the one shown."""
        self.app, self.clock, self.rng, self.ms = app, clock, rng, ms
        self.inset = inset
        self.preview = preview
        st = app.settings
        kind = kind or st["screensaver_type"]
        self.setting = kind if kind in SAVERS else config.DEFAULTS["screensaver_type"]
        sf = st["safe"]
        self.area = pygame.Rect(sf["left"], sf["top"], 640 - sf["left"] - sf["right"],
                                480 - sf["top"] - sf["bottom"])
        self.gen = app.src_gen
        self.blank_until = None
        self._band = None
        self.impl = None
        if self.setting == "shuffle":
            self.every_s = 60.0 * saveropts.get(st, "shuffle", "every")
            self.pool = saveropts.shuffle_set(st)
            self._begin(self.rng.choice(self.pool))
        else:
            self._begin(self.setting)

    def _begin(self, kind):
        """Show the saver of one type (at the start, and at each Shuffle change)."""
        self.close()
        st = self.app.settings
        self.type = kind
        self.opts = saveropts.all_of(st, kind)
        self.begun_at = self.clock()
        self.loaded_at = None
        self.first_frame = True
        if kind == "bounce":
            from .savers.bounce import BounceSaver
            self.name_surf = self._name_surface()
            self.impl = BounceSaver(self, self.opts)
        elif kind == "rain":
            self.impl = RainSaver(self, self.opts)
        else:
            import importlib
            mod = importlib.import_module(".savers." + saveropts.MODULES[kind], __package__)
            self.impl = mod.Saver(self, self.opts)
        if getattr(self, "_light", False) and hasattr(self.impl, "lighten"):
            self.impl.lighten()
        if self.needs_items():
            self.load()

    def _shuffle(self, now):
        """Shuffle: the next saver (never the same one twice in a row). True when changed."""
        if self.setting != "shuffle" or now - self.begun_at < self.every_s:
            return False
        others = [k for k in self.pool if k != self.type] or self.pool
        self._begin(self.rng.choice(others))
        self.blank_until = now + BLANK_S      # black between two savers
        L.info("screensaver shuffle: %s", self.type)
        return True

    def filter_mode(self):
        return "off" if self.inset else self.app.settings["flicker_filter"]

    _filter_mode = filter_mode

    def needs_items(self):
        return self.type == "bounce" and self.opts["art"] == "posters"

    @property
    def rain(self):
        return self.impl.rain if isinstance(self.impl, RainSaver) else None

    @property
    def prefiltered(self):
        """True if the app can skip the frame filter."""
        return self.impl.prefiltered

    # ------------------------------------------------------------ data
    def _name_surface(self):
        app = self.app
        home = getattr(getattr(app, "sources", None), "home", None)
        name = (getattr(home, "server_name", "") or app.secrets.get("server_name") or
                "Batoplex")
        w = min(NAME_MAX_W, draw.width(name, "title"))
        surf = pygame.Surface((w, 40))
        surf.fill(BLACK)
        draw.text(surf, name, "title", C["text2"], 0, 0, w=w)
        return surf

    def load(self):
        """Items from the pinned libraries, on a worker; the reply lands through app.post."""
        app, gen, kind = self.app, self.gen, self.type
        src = getattr(app, "sources", None)
        if src is None:
            return
        self.loaded_at = self.clock()

        def work():
            try:
                items = src.saver_items(app.settings)
            except Exception as e:                  # not fatal: the name shows
                L.info("screensaver items failed: %s", e)
                items = []
            app.post(lambda: self._loaded(gen, items, kind))
        threading.Thread(target=work, daemon=True).start()

    def _loaded(self, gen, items, kind=None):
        if not self.alive() or gen != self.app.src_gen or (kind and kind != self.type):
            return
        self.rng.shuffle(items)
        self.impl.set_items(items)
        L.info("screensaver: %d items", len(items))

    LIGHT_MS = 10.0                 # A mean field above this lightens the saver
    LIGHT_N = 120

    def note_field(self, ms):
        """The app's cost of a drawn field. After LIGHT_N fields with a mean above LIGHT_MS
        (a weak box), the saver lowers its work once (lighten()); a capable box never gets
        there, so it keeps full quality."""
        if getattr(self, "_light", False) or self.inset:
            return
        n, tot = getattr(self, "_cost", (0, 0.0))
        n, tot = n + 1, tot + ms
        self._cost = (n, tot)
        if n >= self.LIGHT_N:
            self._cost = (0, 0.0)
            if tot / n > self.LIGHT_MS:
                self._light = True
                fn = getattr(self.impl, "lighten", None)
                if fn is not None:
                    fn()
                L.info("screensaver: mean field %.1f ms, lighter mode", tot / n)

    def rare(self, step):
        """Preview: LB (-1) or RB (1) shows the previous or next rare moment of the saver
        shown. False when it has none (the press then wakes it)."""
        fn = getattr(self.impl, "rare", None)
        return bool(fn and fn(step))

    def close(self):
        """The saver ends (a wake, playback, a sign-out)."""
        fn = getattr(self.impl, "close", None)
        if fn is not None:
            fn()

    def alive(self):
        """True while this saver shows (the app's saver, or a preview that holds it)."""
        return self.app.saver is self or getattr(self, "held", False)

    def sources_changed(self):
        if self.needs_items():
            self.load()

    def update(self):
        """Return True when the frame changes. Use band() to get the changed area."""
        now = self.clock()
        self._band = None
        if self._shuffle(now):
            return True
        if self.blank_until is not None:
            if now < self.blank_until:
                return False
            self.blank_until = None
        if self.loaded_at is not None and now - self.loaded_at >= RELOAD_S:
            self.load()
        changed = self.impl.update(self.ms(), now)
        if self.first_frame:
            self.first_frame = False
            return True
        if changed and not self.prefiltered:
            self._band = self.impl.band()
        return changed

    def band(self):
        """Return the changed area, or None for a full frame."""
        return self._band

    def draw(self, s):
        if self.blank_until is not None:
            s.fill(BLACK)
        else:
            self.impl.draw(s)
