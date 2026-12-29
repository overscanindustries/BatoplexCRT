"""Theme palettes and contrast checks. Import tokens only inside apply() to avoid a cycle."""
import colorsys
from dataclasses import dataclass

# Floors. Contrast is WCAG; "lower of on-bg and on-raised".
FLOORS = {"text": 7.0, "text2": 7.0, "dim": 4.5, "accent": 3.0, "ink_accent": 4.5,
          "ink_focus": 7.0, "focus_accent": 1.5, "error": 3.0}
FLOORS_HC = {"text": 12.0, "text2": 12.0, "dim": 9.0, "accent": 3.0}
MAX_SAT = 0.80
CH_MIN, CH_MAX = 16, 235

ROLES = ("bg", "raised", "track", "text", "text2", "dim", "accent", "focus", "ink", "ok",
         "error")


@dataclass(frozen=True)
class Theme:
    key: str
    name: str
    palette: dict
    sounds: str = None


# Use a less saturated gold to keep the accent within the CRT color limits.
STOCK_ACCENT, STOCK_ACCENT_FALLBACK, PLEX_ACCENT = "#E6A332", "#E0B040", "#E5A00D"
STOCK_FOCUS, STOCK_FOCUS_FALLBACK = "#EBE8D8", "#D8D8D2"

STOCK = Theme("stock", "Stock", {
    "bg": "#181818", "raised": "#282828", "track": "#494844",
    "text": "#EBEBE6", "text2": "#C4C3BB", "dim": "#9D9C95",
    "accent": STOCK_ACCENT, "focus": STOCK_FOCUS, "ink": "#181816",
    "ok": "#58B878", "error": "#D8604C",
})

MIDNIGHT = Theme("midnight", "Midnight", {
    "bg": "#10162A", "raised": "#182944", "track": "#354D6B",
    "text": "#E4EAEB", "text2": "#B5C8D8", "dim": "#90A5C0",
    "accent": "#34BCAC", "focus": "#C8EBDE", "ink": "#101624",
    "ok": "#58B878", "error": "#E0705C",
})

HEARTH = Theme("hearth", "Hearth", {
    "bg": "#1C1410", "raised": "#30221C", "track": "#584032",
    "text": "#EBE3D5", "text2": "#D2BBA6", "dim": "#AB9682",
    "accent": "#DC804E", "focus": "#EBD7AD", "ink": "#201610",
    "ok": "#7CB868", "error": "#E0705C",
}, sounds="hearth")

THEMES = {t.key: t for t in (STOCK, MIDNIGHT, HEARTH)}

cur = STOCK
high_contrast = False
version = 0


# ------------------------------------------------------------ colour maths

def rgb(h):
    if isinstance(h, tuple):
        return h
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def hexs(c):
    return "#%02X%02X%02X" % tuple(c)


def luminance(c):
    def lin(v):
        v /= 255.0
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(v) for v in rgb(c))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = luminance(a), luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def saturation(c):
    r, g, b = (v / 255.0 for v in rgb(c))
    return colorsys.rgb_to_hsv(r, g, b)[1]


def mix(a, b, t):
    """t of the way from a to b, rounded."""
    a, b = rgb(a), rgb(b)
    return hexs(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


# ------------------------------------------------------------ resolve and check

def resolve(theme=None, hc=False):
    """Copy the palette and apply High Contrast when selected."""
    p = dict((theme or STOCK).palette)
    if hc:
        p["text2"] = p["text"]
        p["dim"] = mix(p["dim"], p["text"], 0.60)
        p["raised"] = p["bg"]
        p["track"] = mix(p["track"], p["text"], 0.25)
    return p


def checks(p):
    """The measured values of a resolved palette: {check: value}."""
    def low(role):
        return min(contrast(p[role], p["bg"]), contrast(p[role], p["raised"]))
    out = {k: low(k) for k in ("text", "text2", "dim", "accent", "error")}
    out["ink_accent"] = contrast(p["ink"], p["accent"])
    out["ink_focus"] = contrast(p["ink"], p["focus"])
    out["focus_accent"] = contrast(p["focus"], p["accent"])
    out["sat"] = max(saturation(v) for v in p.values())
    out["ch_min"] = min(min(rgb(v)) for v in p.values())
    out["ch_max"] = max(max(rgb(v)) for v in p.values())
    return out


def failures(p, hc=False):
    """The checks a resolved palette fails: [] when it passes every floor."""
    m = checks(p)
    floors = dict(FLOORS, **(FLOORS_HC if hc else {}))
    bad = ["%s %.2f < %.1f" % (k, m[k], f) for k, f in floors.items() if m[k] < f]
    if m["sat"] > MAX_SAT:
        bad.append("saturation %.3f" % m["sat"])
    if m["ch_min"] < CH_MIN or m["ch_max"] > CH_MAX:
        bad.append("channels %d-%d" % (m["ch_min"], m["ch_max"]))
    return bad


# ------------------------------------------------------------ apply

def _setting(settings, key, default):
    if settings is None:
        return default
    try:
        v = settings[key]
    except (KeyError, TypeError):
        return default
    return default if v is None else v


def colors(theme=None, hc=False):
    """tokens.C contents: role -> (r, g, b)."""
    p = resolve(theme, hc)
    return {k: rgb(v) for k, v in p.items()}


def apply(settings=None):
    """Resolve the palette for the settings and change tokens in place. Every module keeps its
    `from .tokens import C`. Returns the new version."""
    global cur, high_contrast, version
    from . import tokens
    cur = THEMES.get(_setting(settings, "theme", "stock"), STOCK)
    high_contrast = bool(_setting(settings, "high_contrast", False))
    tokens.C.clear()
    tokens.C.update(colors(cur, high_contrast))
    tokens.SCRIM = tokens.SCRIM_HC if high_contrast else tokens.SCRIM_BASE
    tokens.GAIN.clear()
    tokens.GAIN.update(tokens.GAIN_HC if high_contrast else tokens.GAIN_BASE)
    version += 1
    return version
