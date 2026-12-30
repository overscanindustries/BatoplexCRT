"""Screen saver types and their options. No pygame here: config.py reads it."""

ON_OFF = [(False, "Off"), (True, "On")]          # right turns on
SPEED = [("slow", "Slow"), ("normal", "Normal"), ("fast", "Fast")]
SIZE = [("small", "Small"), ("medium", "Medium"), ("large", "Large")]

# The visualizer when the engine runs, else the album art.
MUSIC = ("music", "During Music", [("vis", "Visualizer"), ("album", "Album Art"),
                                   ("keep", "Screen Saver")], "vis", None)

SAVERS = {
    "maze": ("3D Maze", []),
    "aquarium": ("Aquarium", [
        ("style", "Tank Style", [("peaceful", "Peaceful"), ("classic", "Classic"),
                                  ("lively", "Lively")], "classic", None),
        ("moon", "Lighting", [("off", "Daylight"), ("20", "Day & Night"), ("always", "Moonlight")],
         "20", None),
        ("feed", "Feeding", [("off", "Off"), ("rare", "Rarely"), ("normal", "Normal"),
                             ("often", "Often")], "normal", None),
    ]),
    "bounce": ("Bounce", [
        ("art", "Show", [("posters", "Posters"), ("dvd", "DVD Video Logo")], "posters", None),
        ("logo", "Logo Style", [("classic", "Classic"), ("mark", "Official"), ("oval", "Oval")],
         "classic", ("art", "dvd")),
        ("count", "Count", [(n, str(n)) for n in range(1, 6)], 1, None),
        ("colors", "Change Color", ON_OFF, True, ("art", "dvd")),
        ("speed", "Speed", SPEED, "normal", None),
        ("size", "Size", SIZE, "medium", None),
    ]),
    "rain": ("Digital Rain", [
        ("color", "Color", [("green", "Green"), ("amber", "Amber"), ("white", "White"),
                            ("accent", "Theme Color")], "green", None),
        ("speed", "Speed", SPEED, "normal", None),
        ("density", "Density", [("low", "Low"), ("normal", "Normal"), ("high", "High")],
         "normal", None),
        ("size", "Text Size", SIZE, "medium", None),
        ("glyphs", "Characters", [("kana", "Katakana"), ("ascii", "Latin"), ("binary", "Binary")],
         "kana", None),
    ]),
    "art": ("Library Art", []),
    "fire": ("Fireplace", []),
    "flying": ("Flying Objects", [
        ("objects", "Objects", [("toasters", "Toasters"), ("tvs", "CRT TVs"), ("mixed", "Mixed")],
         "toasters", None),
    ]),
    "city": ("Night City", []),
    "pong": ("Pong", []),
    "stars": ("Starfield", []),
    "weather": ("Weather", [
        ("place", "Location", [("auto", "Automatic"), ("custom", "ZIP or City")], "auto", None),
        ("units", "Units", [("auto", "Automatic"), ("f", "°F"), ("c", "°C")], "auto", None),
    ]),
    "shuffle": ("Shuffle", [
        ("every", "Change Every", [(5, "5 Minutes"), (10, "10 Minutes"), (30, "30 Minutes")],
         10, None),
    ]),
}
NO_MUSIC_ROW = ("weather",)             # Weather plays its own playlist; all others share global During Music
# The types drawn by a module in batoplex/savers/ (class Saver). Bounce, Entertainment and
# Digital Rain have their own code in saver.py.
MODULES = {"stars": "stars", "pong": "pong", "fire": "fire",
           "weather": "weather", "aquarium": "aquarium", "flying": "flying",
           "city": "city", "maze": "maze"}


def label(kind):
    return SAVERS[kind][0] if kind in SAVERS else kind


def options(kind):
    """All options of a type, During Music last."""
    opts = list(SAVERS[kind][1]) if kind in SAVERS else []
    if kind not in NO_MUSIC_ROW:
        opts.append(MUSIC)
    return opts


def customize_options(kind):
    """The options shown on the Customize page for one type."""
    return list(SAVERS[kind][1]) if kind in SAVERS else []


def option(kind, key):
    for o in options(kind):
        if o[0] == key:
            return o
    raise KeyError((kind, key))


def get(settings, kind, key):
    """The value of an option: the saved one, else the default. A saved value that is no
    longer a choice (a hand edit, an older build) gives the default."""
    o = option(kind, key)
    if key == "music":
        try:
            v = settings["screensaver_music"]
        except KeyError:
            saved = ((settings["saver_opts"] or {}).get(kind) or {})
            v = saved.get(key, o[3])
        return v if any(v == c[0] and type(v) is type(c[0]) for c in o[2]) else o[3]
    saved = ((settings["saver_opts"] or {}).get(kind) or {})
    v = saved.get(key, o[3])
    return v if any(v == c[0] and type(v) is type(c[0]) for c in o[2]) else o[3]   # 1.0, 0


def aquarium_style(settings):
    """Only an exact match can use a preset name for an older population."""
    raw = (settings["saver_opts"] or {}).get("aquarium") or {}
    if "style" in raw:
        return get(settings, "aquarium", "style")
    if raw.get("sp_classic") or raw.get("shrimp", True) is not True:
        return "custom"
    pair = raw.get("fish", "normal"), raw.get("activity", "normal")
    if pair == ("few", "calm"):
        return "peaceful"
    return "classic" if pair == ("normal", "normal") else "custom"


def put(settings, kind, key, value):
    """Set an option. Only values that differ from the default are kept."""
    o = option(kind, key)
    if key == "music":
        settings["screensaver_music"] = value
        return
    opts = dict(settings["saver_opts"] or {})
    mine = dict(opts.get(kind) or {})
    if value == o[3]:
        mine.pop(key, None)
    else:
        mine[key] = value
    if kind == "aquarium" and key == "style":
        for legacy in ("fish", "shrimp", "activity", "sp_classic"):
            mine.pop(legacy, None)
    if mine:
        opts[kind] = mine
    else:
        opts.pop(kind, None)
    settings["saver_opts"] = opts


def visible(settings, kind):
    """The options that show for the current values (a `when` hides a row)."""
    return [o for o in customize_options(kind) if shows(settings, kind, o)]


def shows(settings, kind, o):
    if o[4] is None:
        return True
    v, want = get(settings, kind, o[4][0]), o[4][1]
    return v in want if isinstance(want, tuple) else v == want


def all_of(settings, kind):
    """{key: value} for every option of the type, and its extra values."""
    d = {o[0]: get(settings, kind, o[0]) for o in options(kind)}
    if kind == "aquarium":
        # Read old Classic populations without offering individual controls.
        raw = (settings["saver_opts"] or {}).get(kind) or {}
        for k, allowed in (("fish", ("few", "normal", "many")),
                           ("activity", ("calm", "normal", "lively")),
                           ("shrimp", (True, False, "only")), ("bursts", (True, False))):
            if k in raw and any(type(raw[k]) is type(v) and raw[k] == v for v in allowed):
                d[k] = raw[k]
    for k in EXTRA.get(kind, ()):
        d[k] = extra(settings, kind, k)
    return d


# Values that are not pick lists (the Weather place and playlist): kept beside the options.
EXTRA = {"weather": ("where", "playlist"), "shuffle": ("set",),
         "aquarium": ("sp_classic",)}
# Shuffle's default set: every type but Entertainment (it needs pinned art) and Weather
# (its network and music).
SHUFFLE_OUT = ("shuffle", "art", "weather")


def shuffle_set(settings):
    """The marked types of Shuffle (the default set when none is saved; never empty)."""
    s = [k for k in (extra(settings, "shuffle", "set") or []) if k in SAVERS and k != "shuffle"]
    return s or [k for k in SAVERS if k not in SHUFFLE_OUT]


def extra(settings, kind, key):
    return ((settings["saver_opts"] or {}).get(kind) or {}).get(key)


def put_extra(settings, kind, key, value):
    opts = dict(settings["saver_opts"] or {})
    mine = dict(opts.get(kind) or {})
    if value is None:
        mine.pop(key, None)
    else:
        mine[key] = value
    if mine:
        opts[kind] = mine
    else:
        opts.pop(kind, None)
    settings["saver_opts"] = opts


# Aquarium species: (key, label, tank). Each tank keeps its own list (sp_<tank>); none saved:
# the default list. Mixed lists all of them; its default is the Mixed tank as it was.
AQ_SPECIES = [
    ("clown", "Clownfish", "reef"), ("yellowtang", "Yellow Tang", "reef"),
    ("idol", "Moorish Idol", "reef"), ("lion", "Lionfish", "reef"),
    ("parrot", "Parrotfish", "reef"), ("puffer", "Pufferfish", "reef"),
    ("butterfly", "Butterflyfish", "reef"), ("mandarin", "Mandarinfish", "reef"),
    ("seahorse", "Seahorse", "reef"), ("jelly", "Jellyfish", "reef"),
    ("goldfish", "Goldfish", "fresh"), ("angel", "Angelfish", "fresh"),
    ("discus", "Discus", "fresh"), ("betta", "Betta", "fresh"),
    ("tetra", "Neon Tetra", "fresh"), ("guppy", "Guppy", "fresh"),
    ("pleco", "Pleco", "fresh"), ("cory", "Cory Catfish", "fresh"),
]
AQ_CLASSIC = ("goldfish", "angel", "discus", "betta", "guppy", "cory")
AQ_MIXED = ("clown", "yellowtang", "idol", "lion", "puffer", "seahorse", "jelly", "goldfish",
            "angel", "discus", "betta", "tetra", "guppy", "cory")


def aq_choices(tank):
    """The species the list of a tank shows, in order."""
    if tank == "classic":
        tank = "fresh"
    return [k for k, _l, t in AQ_SPECIES if tank == "mixed" or t == tank]


def aq_default(tank):
    if tank == "classic":
        return list(AQ_CLASSIC)
    return list(AQ_MIXED) if tank == "mixed" else aq_choices(tank)


def aq_species(settings, tank):
    """(the species on for a tank, True when it is the default list). Never empty."""
    return aq_from(tank, extra(settings, "aquarium", "sp_" + tank))


def aq_from(tank, saved):
    """aq_species() from the saved list (None: the default)."""
    ok = aq_choices(tank)
    s = [k for k in ok if k in saved] if isinstance(saved, list) else []
    return (s, False) if s else (aq_default(tank), True)


def put_aq_species(settings, tank, keys):
    """Keep the list; the default list is not saved."""
    keys = [k for k in aq_choices(tank) if k in keys]
    same = sorted(keys) == sorted(aq_default(tank))
    put_extra(settings, "aquarium", "sp_" + tank, None if same or not keys else keys)


# The help line of each Screen Saver page row, by "<type>.<key>", then "<key>"
# (an option row's key without its "opt:" prefix). 52 characters at most.
HELP = {
    "min": "How long the screen sits idle before it starts",
    "type": "Pick what the screen saver shows",
    "customize": "Change options for this screen saver",
    "preview": "See it full screen; press any button to stop",
    "restore": "Restore the Aquarium options to their defaults",
    "aquarium.preview": "See it full screen (Left/Right trigger events)",
    "music": "What the screen saver shows while music plays",
    "set": "Choose the screen savers Shuffle uses",
    "where": "Type a ZIP code or a city name",
    "playlist": "A music playlist to play with the weather",
    "bounce.speed": "How fast posters or logos move",
    "rain.speed": "How fast the characters fall",
    "bounce.art": "Bounce your posters or a DVD Video logo",
    "bounce.logo": "The style of the DVD Video logo",
    "bounce.count": "How many bounce at one time",
    "bounce.colors": "Change the logo color each time it hits a wall",
    "bounce.size": "How big the posters or logos are",
    "rain.size": "How big the falling characters are",
    "rain.color": "The color of the characters",
    "rain.density": "How many columns fall at one time",
    "rain.glyphs": "Which characters fall",
    "aquarium.style": "How many fish and how active they are",
    "aquarium.feed": "How often food drops into the tank",
    "aquarium.moon": "Switch between daylight and moonlight, or keep one",
    "flying.objects": "Which objects fly across the screen",
    "shuffle.every": "How long each screen saver shows",
    "weather.place": "Detect location automatically, or set a ZIP or city",
    "weather.units": "Show temperatures in °F or °C",
}


def help_for(kind, key):
    """The help line of a Screen Saver page row ("opt:" stripped), or ""."""
    if key.startswith("opt:"):
        key = key[4:]
    return HELP.get("%s.%s" % (kind, key)) or HELP.get(key, "")
