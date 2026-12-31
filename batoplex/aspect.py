"""Display calibration and video scaling on a 4:3 television."""
from . import tokens

MODES = [("full", "Full Picture"), ("partial", "Partial Zoom"), ("fill", "Zoom to Fill")]
LABEL = dict(MODES)
DEFAULT = "full"
SCREEN = 4 / 3
CALIBRATION = {"left": 0, "top": 0, "right": 0, "bottom": 0,
               "square": tokens.CAL_SQUARE, "subtitle": 0}


def valid(mode):
    return mode if isinstance(mode, str) and mode in LABEL else DEFAULT


def calibration(settings):
    try:
        return settings["calibration"]
    except KeyError:
        return CALIBRATION


def normalize(cal):
    """Keep saved and interactive measurements within the same limits."""
    result = dict(CALIBRATION)
    if isinstance(cal, dict):
        for key in result:
            value = cal.get(key)
            if type(value) is not int:
                continue
            if key == "square":
                size = tokens.CAL_SQUARE
                result[key] = max(size * 3 // 4, min(size * 5 // 4, value)) & ~1
            else:
                limit = tokens.CAL_SUB_MAX if key == "subtitle" else tokens.CAL_MAX
                result[key] = max(0, min(limit, value)) // tokens.CAL_STEP * tokens.CAL_STEP
    return result


def safe_area(cal):
    """The measured edges and the design margins both start at the screen edges."""
    return {edge: max(value, cal[edge]) for edge, value in tokens.SAFE.items()}


def subtitle_scale(settings):
    try:
        return float(settings["sub_scale"])
    except (KeyError, TypeError, ValueError):
        return 1.0


def subtitle_bottom(settings):
    """Distance from the bottom of the display. Zero selects automatic placement."""
    cal = calibration(settings)
    gap = tokens.CAL_SUB_GAP
    return max(cal["bottom"] + gap, cal["subtitle"] or settings["safe"]["bottom"] + gap)


def pixel_ratio(cal):
    # A narrower grid square means the physical pixels are wider.
    return tokens.CAL_SQUARE / cal["square"]


def video_rect(cal):
    # The logical canvas ends before the spare column. Use the entire output at reset.
    right = tokens.CANVAS_W - cal["right"] if cal["right"] else tokens.MODE_W
    return (cal["left"], cal["top"], right - cal["left"],
            tokens.MODE_H - cal["top"] - cal["bottom"])


def margin_ratios(rect):
    """mpv truncates each margin to pixels. Stay just above the integer boundary."""
    x, y, w, h = rect
    width, height = tokens.MODE_W, tokens.MODE_H

    def ratio(px, size):
        return (px + 0.001) / size if px else 0.0

    return {"left": ratio(x, width), "top": ratio(y, height),
            "right": ratio(width - x - w, width), "bottom": ratio(height - y - h, height)}


def four_three(ratio):
    """Allow the rounding of standard-definition transfers. Unknown ratios do not match."""
    return SCREEN * 0.95 <= ratio <= SCREEN * 1.05


def panscan(mode, source, screen=SCREEN):
    """mpv interpolates scale, while Partial Zoom removes half the width lost at Fill."""
    # Protect native 4:3, including the rounded ratios of standard-definition transfers.
    if not source or screen <= 0 or source <= SCREEN * 1.05 or source <= screen:
        return 0.0
    if mode == "fill":
        return 1.0
    if mode == "partial":
        # At fill the visible fraction is screen/source. The midpoint in visible
        # width gives this fraction of the distance between fit and fill scales.
        return screen / (source + screen)
    return 0.0
