"""Weather map data. The atlas and the radar use Web Mercator at zoom 7."""
import base64
import io
import json
import math
import os
import time
import urllib.request
import zipfile
import zlib

import pygame

from . import config, weather

SIDE, WORLD = 1024, 32768
ATLAS = os.path.join(config.APP_DIR, "art", "saver", "weather.zip")
# A 512-pixel tile at zoom 6 spans 512 atlas pixels at zoom 7.
RADAR_SPAN = (432, 256)
SIZE = (128, 76)
RADAR_S = 600
MAX_AGE = 1800
HOST = "https://tilecache.rainviewer.com"


def project(lat, lon):
    a = math.radians(max(-85.0511, min(lat, 85.0511)))
    return (round((lon + 180) * WORLD / 360),
            round((1 - math.asinh(math.tan(a)) / math.pi) * WORLD / 2))


class Area:
    """Keep station positions and roads on the same projection as the radar."""
    def __init__(self, place, size, regional=False):
        self.cx, self.cy = project(place["lat"], place["lon"])
        self.width, self.height = size
        self.span = (1240, 640) if regional else RADAR_SPAN

    def offset(self, x, y):
        w, h = self.span
        return ((x-self.cx + WORLD//2) % WORLD - WORLD//2 + w//2, y-self.cy+h//2)

    def pixel(self, lat, lon):
        return self.scaled(*self.offset(*project(lat, lon)))

    def scaled(self, dx, dy):
        return (round(dx*self.width/self.span[0]), round(dy*self.height/self.span[1]))

    def _tiles(self):
        w, h = self.span
        x, y = self.cx-w//2, self.cy-h//2
        for i in range(x // SIDE, (x+w-1) // SIDE + 1):
            for j in range(y // SIDE, (y+h-1) // SIDE + 1):
                key = "%d-%d" % (i % (WORLD // SIDE), j)
                yield key, (i * SIDE - x, j * SIDE - y)

    def _cities(self, archive):
        cities = []
        w, h = self.span
        for key, _ in self._tiles():
            if key + ".cities" in archive.NameToInfo:
                for name, lat, lon, pop in json.loads(archive.read(key + ".cities")):
                    dx, dy = self.offset(*project(lat, lon))
                    if 0 <= dx < w and 0 <= dy < h:
                        cities.append((pop, name, lat, lon))
        return sorted(cities, reverse=True)

    def destinations(self, limit=12):
        """Pick separated population centers without loading any map images."""
        with zipfile.ZipFile(ATLAS) as z:
            cities = self._cities(z)
        chosen = []
        positions = [(self.width//2, self.height//2)]
        for _, name, lat, lon in cities:
            x, y = self.pixel(lat, lon)
            if not (.12 < x/self.width < .88 and .05 < y/self.height < .95):
                continue
            if any(math.hypot(x-px, y-py) < 58 for px, py in positions):
                continue
            positions.append((x, y))
            chosen.append((name, round(lat, 2), round(lon, 2)))
            if len(chosen) == limit:
                break
        return chosen

    def atlas(self, palette):
        w, h = self.span
        base = pygame.Surface((w, h))
        base.fill(palette[0])
        roads = []
        with zipfile.ZipFile(ATLAS) as z:
            cities = self._cities(z)
            for key, origin in self._tiles():
                if key in z.NameToInfo:
                    tile = pygame.image.frombytes(z.read(key), (SIDE, SIDE), "P")
                    tile.set_palette(palette)
                    base.blit(tile, origin)
                if key + ".roads" in z.NameToInfo:
                    for route, px, py in json.loads(z.read(key + ".roads")):
                        dx, dy = self.offset(px, py)
                        if 0 <= dx < w and 0 <= dy < h:
                            roads.append((route, *self.scaled(dx, dy)))
        scale = pygame.transform.smoothscale if w > self.width else pygame.transform.scale
        return scale(base, (self.width, self.height)), cities, roads


def _tile(path):
    req = urllib.request.Request(HOST + path, headers={"User-Agent": "BatoplexCRT/" + config.VERSION})
    with urllib.request.urlopen(req, timeout=weather.TIMEOUT_S) as r:
        data = r.read(2 ** 21)
    if data[:8] != b'\x89PNG\r\n\x1a\n' or data[16:24] != b'\0\0\2\0' * 2:
        raise ValueError("Unexpected radar tile")
    return pygame.image.load(io.BytesIO(data))


def _level(color):
    """Universal Blue rain palette, without smoothing or snow overlays."""
    r, g, b, alpha = color
    if alpha < 150:
        return 0
    if alpha < 255:
        return 1
    if (b == 255 and r == 255) or (r, g, b) == (0, 255, 0):  # 55 dBZ and above.
        return 6
    if b > r:  # Blue, 15 to 34 dBZ.
        return 1 if g > 163 else 2
    if b or g <= 68:
        return 5
    return 3 if g > 170 else 4


def radar(place, previous=None):
    """Keep six ten-minute frames. Reuse frames already in the cache."""
    if abs(place["lat"]) >= 85:
        return None
    coords = "/512/6/%.2f/%.2f/" % (place["lat"], place["lon"])
    data = weather._get("https://api.rainviewer.com/public/weather-maps.json")
    past = data["radar"]["past"][-6:]
    if not past or not 0 <= time.time() - past[-1]["time"] < MAX_AGE:
        return None
    mask = _tile("/v2/coverage/0" + coords + "0/0_0.png")
    if mask.get_at((256, 256)).a > 127:
        return None
    saved = dict(previous["frames"]) if previous and previous.get("height") == SIZE[1] else {}
    frames = []
    for item in past:
        stamp = item["time"]
        pixels = saved.get(stamp)
        if not pixels:
            tile = _tile(item["path"] + coords + "2/0_0.png")
            crop = pygame.Rect((0, 0), RADAR_SPAN)
            crop.center = tile.get_rect().center
            small = pygame.transform.scale(tile.subsurface(crop), SIZE)
            raw = bytes(_level(small.get_at((x, y))) for y in range(SIZE[1]) for x in range(SIZE[0]))
            pixels = base64.b64encode(zlib.compress(raw)).decode("ascii")
        frames.append((stamp, pixels))
    return {"frames": frames, "time": time.time(), "height": SIZE[1]}


def levels(encoded):
    return zlib.decompress(base64.b64decode(encoded))
