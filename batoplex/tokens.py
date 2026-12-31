"""Design tokens for the 480i interface.

All values are canvas pixels on a 640x480 logical canvas. Vertical values are even
and on a 4 px grid so horizontal edges stay stable on a 480i picture.
"""

MODE_W, MODE_H = 641, 480          # framebuffer = X mode (641x480 interlaced)
CANVAS_W, CANVAS_H = 640, 480      # logical canvas, placed at x 0; column 640 is spare

# Minimum margins for menu content, independent of video calibration.
SAFE = {"left": 40, "right": 40, "top": 36, "bottom": 36}
CAL_MAX, CAL_STEP = 72, 4
CAL_SQUARE, CAL_BRACKET = 160, 40
CAL_SUB_GAP, CAL_SUB_MAX = 8, 160
# Barlow SemiBold at 24 px matches mpv's 50-unit text subtitles on 480-line output.
SUB_FONT_SIZE, SUB_SAMPLE_SIZE = 50, 24


# Palette roles. theme.apply() fills C in place; the end of this file fills
# it with Stock so a module that never calls apply() still draws.
C = {}

GAIN_BASE = {"art": 0.92, "unfocused_poster": 0.84, "unfocused": 0.72,
             "backdrop": 1.0, "backdrop_detail": 1.0}
GAIN = dict(GAIN_BASE)

# (font file key, size, line box, uppercase).
TYPE = {
    "home_title": ("bold", 36, 40, False),
    "home_row": ("bold", 22, 24, False),
    "display": ("bold", 44, 52, False),
    "title":   ("bold", 32, 40, False),
    "heading": ("bold", 24, 28, False),
    "label":   ("semi", 22, 24, False),
    "list":    ("cond_semi", 22, 24, False),
    "body":    ("semi", 20, 26, False),
    "small":   ("semi", 18, 24, False),
    "tag":     ("bold", 16, 20, True),
    "code":    ("cond_bold", 96, 100, True),
}

FONT_FILES = {
    "weather": "LiberationSans-Bold.ttf",
    "cond_bold": "BarlowCondensed-Bold.ttf",
    "cond_semi": "BarlowCondensed-SemiBold.ttf",
    "semi": "Barlow-SemiBold.ttf",
    "bold": "Barlow-Bold.ttf",
    "rain": "NotoSansJP-Rain.ttf",       # Digital Rain only: 60 glyphs
}

# Home keeps the title, details and active row fixed as the preview scrolls.
# Embedded rows leave space for the parent screen's controls.
HOME = {
    "title_w": 360,
    "poster": (112, 168), "poster_f": (114, 172), "poster_radius": 6,
    "outline_ramp": (220, 320),  # Fade the text outline in as the backdrop gets brighter.
    "logo": (344, 68), "title_height": 80, "min_title_h": 56, "preview": 32, "min_preview": 20,
    "row_spacing": 16, "preview_gap": 8, "meta_gap": 12, "hint_space": 32,
    "embedded_f": (114, 172), "poster_mid": (112, 170),
    "gap": 20, "pitch": 132,
    "gap_title_meta": 4, "gap_hero_row": 20, "gap_label_row": 12, "row_bottom_inset": 8,
    "hero_top_min": 8,
}
LOGO = (HOME["title_w"], 100)
LOGO_MIN = (64, 32)
LOGO_MAX_SCALE = 3
LOGO_MIN_H = 18
LOGO_WAIT = 250               # ms to wait for a logo before showing a stable text title
SEEK_PREVIEW = (160, 96)
PREVIEW_GAP = 8
BACKDROP = (640, 360)
FOCUS_OUTLINE, FOCUS_KEYLINE = 4, 2
PROGRESS_H, PROGRESS_INSET = 4, 8

# Two complete poster rows fit below the toolbar once the tabs slide away.
VIDEO_GRID = dict(cols=4, pw=117, ph=176, gap=HOME["gap"], pitch=188)
WIDE_VIDEO_GRID = dict(VIDEO_GRID, pw=125, ph=180, toolbar=40)
SMALL_POSTER_GRID = dict(cols=5, pw=96, ph=144, gap=12, pitch=156)
VIDEO_TABS = {"height": 28, "gap": 8, "padding": 8, "toolbar": 44,
              "chip_text": 100, "heading_gap": 16}
DETAIL = {"portrait": 88, "summary_w": 428, "action": 124, "btn": (48, 40), "btn_gap": 8}
# Detail page rows: the cell of a row by its item type. Art ends on the focused
# art's bottom (ftop + fh_end), so the two text lines under it align.
DETAIL_ROWS = {
    "person": {"pw": 112, "ph": 112, "fw": 116, "fh": 116, "pitch": 132, "round": True},
    "clip": {"pw": 160, "ph": 88, "fw": 164, "fh": 92, "pitch": 180, "round": False},
}
DETAIL_ART_END = 128             # px from the row top to the art bottom of person and clip cells

SEARCH = {"poster": (96, 144), "cols": 3}
EPISODES = {"visible": 3, "still": (156, 88), "pitch": 172, "caption": 28}

# ------------------------------------------------------------ geometry
# Vertical values are multiples of 4.
SPACE = (4, 8, 12, 16, 20, 24, 32, 48)
RADIUS = 6
PLAYER_ART = 240
PANEL_ICON = 24
INSET = 16                     # text inset in rows, buttons, chips, panels, toasts
PANEL_PAD, DIALOG_PAD = 8, 24
CTRL_H = 40                    # buttons, icon buttons, skip, toast, PIN keys
CHIP_H = 32                    # tabs, chips, text field, on-screen keys
ICON_BTN_W = 48
BTN_GAP, BTN_PAD, BTN_MIN_W = 8, 16, 96
ROW_H, ROW_PITCH = 40, 44
ROW_COMPACT_H, ROW_COMPACT_PITCH = 32, 36
ROW_TWO_H, ROW_TWO_PITCH = 56, 60
HEAD_H = 36
GROUP_GAP = 16          # the space between two groups with no heading
SCROLLBAR_W, CUE = 4, 12
SCRIM = 176
OVERLAY_ALPHA = 230
DIALOG_W, MENU_W = 360, 320
MENU_EXTRA = 56
PANEL_EDGE, PANEL_ROW_W = 256, 240
TOAST_GAP = 24                 # toast to clock

# ------------------------------------------------------------ motion, ms
INSTANT, FAST, BASE, SETTLE, SLOW = 0, 117, 167, 250, 300
ROW_FADE, OVERLAY_FADE = 133, 100
TOAST_IN, TOAST_HOLD, TOAST_OUT = 100, 2500, 167
AMBIENT_DELAY, AMBIENT_IN = 8000, 600
Q_Y, MIN_STEP_Y, Q_X, MIN_STEP_X = 4, 8, 4, 8
FIELD_MS = 1000.0 / 59.94

# D-pad repeat in milliseconds, so the rate does not depend on the loop rate.
REPEAT_DELAY_MS, REPEAT_EVERY_MS = 333, 133
OK_HOLD_MS = 500          # a hold of OK opens the menu (as Menu)
FPS = 60

# Fill C with Stock (theme does not import tokens at its top, so this is not circular).
from . import theme as _theme  # noqa: E402

C.update(_theme.colors())

# Weather uses its own station colors, independent of the menu theme.
WEATHER = {
    "safe": (48, 40, 552, 404),
    "header": 58, "footer": 34, "bevel": 14, "orbit": 4,
    "logo": (100, 78), "logo_radius": 20, "logo_inset": 6,
    "title_gap": 20, "clock_width": 156, "clock_inset": 34,
    "panel_left": 14, "panel_right": 16, "row_pitch": 42, "column_gap": 12,
    "white": (232, 232, 222), "yellow": (231, 205, 81), "shadow": (6, 5, 18),
    "sky": ((21, 8, 65), (35, 17, 78)), "gold": ((222, 80, 24), (63, 25, 54)),
    "sides": ((50, 19, 79), (228, 94, 16)), "panel": ((20, 38, 84), (23, 45, 78)),
    "rim": (48, 102, 182), "band": ((27, 48, 110), (21, 47, 97)),
    "silver": (188, 190, 205),
    "map": [(22, 52, 122), (83, 83, 91), (153, 150, 141), (12, 12, 25), (25, 39, 77), (83, 83, 91)],
    "regional": [(20, 54, 126), (96, 94, 100), (96, 94, 100), (3, 4, 14), (17, 26, 49), (6, 6, 19)],
    "cards": ((145, 156, 235), (24, 49, 212), (7, 15, 74)),
    "radar_header": ((150, 84, 148), (64, 28, 97)),
    "sunrise": ((83, 31, 65), (201, 83, 28)), "moon_sky": ((62, 60, 66), (44, 43, 52)),
    "lunar": ((132, 131, 144), (231, 230, 223)), "earthshine": ((12, 9, 33), (36, 31, 63)),
    "cloud": ((160, 163, 176), (205, 205, 204), (233, 232, 225)),
    "rain": ((53, 68, 142), (55, 92, 170), (57, 142, 201), (91, 195, 222),
             (116, 218, 220), (67, 165, 197), (61, 109, 176)),
    "sun": ((229, 116, 8), (235, 209, 21), (235, 234, 141)),
    "fog": ((76, 76, 76), (190, 189, 185), (226, 226, 219)),
    "crawl_size": 26, "crawl_aspect": 1.30, "crawl_speed": 60, "crawl_gap": 60, "crawl_fade": 14,
    "regional_height": 308, "travel_rows": 4, "travel_symbol": 56,
    "travel_sky": ((14, 65, 114), (5, 12, 65)),
    "station_rows": 7, "station_extra": 6, "moon_size": 94,
    "blue": (28, 49, 123), "red": (177, 52, 52),
    "radar": [(73, 222, 63), (18, 134, 40), (232, 221, 49), (234, 127, 30),
              (215, 43, 28), (130, 15, 25)],
}
