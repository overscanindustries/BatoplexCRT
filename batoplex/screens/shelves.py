"""Home layout. The selected poster stays at the left edge of the active row."""
import time

import pygame

from .. import draw, fonts, tokens
from ..tokens import HOME, C
from . import ep_code, meta_line

PW, PH = HOME["poster"]
FW, FH = HOME["poster_f"]
SQUARE = ("artist", "album", "track", "station")


def geometry(safe, hints):
    """Give up preview space first on displays with large calibration margins."""
    top = safe["top"]
    end = tokens.CANVAS_H - safe["bottom"] - (HOME["hint_space"] if hints else 0)
    line = tokens.TYPE["home_row"][2]
    meta = tokens.TYPE["small"][2]
    before = HOME["gap_title_meta"] + meta + HOME["meta_gap"]
    after = line + HOME["gap_label_row"] + FH
    step = after + HOME["row_spacing"]
    preview_top = step + line + HOME["preview_gap"]
    space = end - top - before
    preview = min(HOME["preview"], space - preview_top - HOME["min_title_h"])
    if preview < HOME["min_preview"]:
        preview = 0
    inset = tokens.SPACE[0]
    if preview:
        room = space - preview_top - preview
    else:
        # With the largest margins and hints, reclaim four pixels from each gap.
        before -= inset
        room = space - after
    room = min(HOME["logo"][1], room)
    label = top + room + before
    ftop = label + line + HOME["gap_label_row"]
    return {"x": safe["left"], "right": tokens.CANVAS_W - safe["right"],
            "title_min_top": top, "title_bottom": top + room,
            "meta_y": top + room + HOME["gap_title_meta"], "label_y": label, "ftop": ftop,
            "bottom": ftop + FH, "step": step, "preview": preview,
            "end": label + preview_top + preview if preview else ftop + FH + inset}


def title(screen, s, item, g):
    x, top, bottom = g["x"], g["title_min_top"], g["title_bottom"]
    w = min(HOME["title_w"], g["right"] - x)
    if item.type != "season" and screen.title_logo(s, item.logo, x, top, HOME["logo"][0],
                                                    bottom - top, bottom=True):
        return
    line = tokens.TYPE["home_title"][2]
    lines = draw.wrap(item.hero_title, "home_title", w, min(2, (bottom - top) // line))
    for i, text in enumerate(lines):
        draw.text(s, text, "home_title", C["text"], x, bottom - (len(lines) - i) * line,
                  w=w, shadow_safe=screen.safe, outline_ramp=HOME["outline_ramp"])


def information(item, width, has_logo):
    """On episodes, reserve the number and time before fitting the name."""
    meta = meta_line(item)
    if item.type == "episode" and (item.show_title or has_logo) and item.title:
        code = ep_code(item, sep=" ")
        rest = meta[len(ep_code(item)):].lstrip(" •")
        fixed = (code + " • " if code else "") + (" • " + rest if rest else "")
        name = draw.ellipsize(fonts.style("small")[0], item.title, width - draw.width(fixed, "small"))
        return " • ".join(p for p in (code, name, rest) if p)
    if item.type in ("movie", "show"):
        return " • ".join(p for p in meta.split(" • ") if p.lower() not in ("not rated", "nr"))
    return meta


def heading(row):
    for prefix in ("Recently Added", "Recently Played"):
        if row.title.startswith(prefix + " in "):
            return prefix + " " + row.title[len(prefix + " in "):]
    return row.title


def paint(screen, s, g):
    item = screen.item
    width = min(HOME["title_w"], g["right"] - g["x"])
    # Fade in the new selection as the row settles. Never overlay two titles.
    offset = int(screen.scroll.value)
    fade = min(1, max(abs(offset) / g["step"], abs(screen.slide.value) / HOME["pitch"]))
    if fade:
        rect = pygame.Rect(g["x"], g["title_min_top"], width + 2, g["label_y"] - g["title_min_top"])
        background = s.subsurface(rect).copy()
    title(screen, s, item, g)
    info = information(item, width, screen.logo_layer is not None)
    draw.text(s, info, "small", C["text2"], g["x"], g["meta_y"], w=width,
              shadow_safe=screen.safe, outline_ramp=HOME["outline_ramp"])
    if fade:
        background.set_alpha(round(fade * 255))
        s.blit(background, rect)

    clip = s.get_clip()
    start = g["label_y"]
    s.set_clip(clip.clip((g["x"], start, g["right"] - g["x"], g["end"] - start)))
    # Include the departing row while moving and the saved selection of each preview.
    first = screen.r - (offset // g["step"] + 1)
    for index in range(max(0, first), min(len(screen.rows), first + 4)):
        y = start + (index - screen.r) * g["step"] + offset
        if y + g["step"] <= start or y >= g["end"]:
            continue
        selected = index == screen.r
        row = screen.rows[index]
        draw.text(s, heading(row), "home_row", C["text"] if selected else C["text2"],
                  g["x"], y, w=g["right"] - g["x"], shadow_safe=screen.safe,
                  outline_ramp=HOME["outline_ramp"])
        active = selected and abs(offset) < g["step"] // 2
        top = y + (g["ftop"] - start if active else tokens.TYPE["home_row"][2] + HOME["preview_gap"])
        posters(s, screen.app.images, row, g, top, active, int(screen.slide.value) if selected else 0)
    s.set_clip(clip)


def posters(s, cache, row, g, top, active, offset):
    pitch = HOME["pitch"]
    clip = s.get_clip()
    key = tokens.FOCUS_KEYLINE
    first = row.focus - (offset + g["x"] - clip.left) // pitch - 1
    for i in range(max(0, first), min(len(row.items), first + clip.width // pitch + 3)):
        item = row.items[i]
        square = item.type in SQUARE
        focused = active and i == row.focus and not offset
        x = g["x"] + (i - row.focus) * pitch + offset
        if focused:
            r = pygame.Rect(x + key, top, FW, FW if square else FH)
        else:
            r = pygame.Rect(x, top + (2 if active else 0), PW, PW if square else PH)
        if r.right <= clip.left or r.x >= clip.right or r.y >= clip.bottom:
            continue
        gain = tokens.GAIN["art" if focused else "unfocused"]
        img = cache.get(item.poster, r.w, r.h, gain)
        if focused and img is None:
            # The preview can already have the standard size when a row comes into focus.
            small = cache.get(item.poster, PW, PW if square else PH, tokens.GAIN["unfocused"])
            if small is not None:
                img = pygame.transform.scale(small, r.size)
        if item.type == "channel":
            item.view_offset_ms = int(max(0, min(item.duration_ms, item.duration_ms -
                                                (item.extra["end"] - time.time()) * 1000)))
        draw.home_poster(s, item, r, img)
        if square:
            draw.text(s, item.title, "small", C["text"] if focused else C["text2"],
                      r.x, r.bottom + 4, w=r.w)
            sub = meta_line(item).split(" • ")[0] if item.type != "artist" else ""
            if sub:
                draw.text(s, sub, "small", C["dim"], r.x, r.bottom + 28, w=r.w)
    if active:
        square = row.items[row.focus].type in SQUARE
        draw.home_frame(s, pygame.Rect(g["x"], top - key, FW + 2 * key,
                                       (FW if square else FH) + 2 * key))
