"""Rebuild the Weather atlas with pygame and the source archives in art/NOTICE.md.

Run python3 tools/make_weather_map.py DIRECTORY from the project root.
One indexed pixel represents one Web Mercator pixel at zoom 7.
"""
import collections
import json
import math
import struct
import sys
import zipfile
from pathlib import Path

import pygame

SIDE, WORLD = 1024, 32768
LAYERS = ("50m_land", "50m_lakes", "10m_roads", "50m_admin_0_boundary_lines_land",
          "10m_admin_1_states_provinces_lines")


def project(lon, lat):
    a = math.radians(max(-85.0511, min(lat, 85.0511)))
    return (round((lon + 180) * WORLD / 360),
            round((1 - math.asinh(math.tan(a)) / math.pi) * WORLD / 2))


def shapes(folder, layer):
    """Read polyline and polygon parts from the Natural Earth shapefiles."""
    name = 'ne_' + layer
    with zipfile.ZipFile(folder / (name + '.zip')) as z:
        roads = layer == '10m_roads'
        if roads:
            db = z.read(name + '.dbf')
            start, stride = struct.unpack_from('<HH', db, 8)
        with z.open(name + '.shp') as f:
            f.read(100)
            while header := f.read(8):
                number, size = struct.unpack('>ii', header)
                buf = f.read(size * 2)
                if len(buf) == 4:  # Null geometry
                    continue
                route = None
                if roads:
                    row = start + (number - 1) * stride
                    if db[row+41:row+70].strip() not in (b'Major Highway', b'Secondary Highway',
                                                           b'Beltway') or int(db[row+1:row+11]) > 8:
                        continue
                    if db[row+681:row+731].strip() == b'Interstate':
                        nameplate = db[row+194:row+219].strip()
                        if nameplate.isdigit():
                            route = int(nameplate)
                n, count = struct.unpack_from('<ii', buf, 36)
                offsets = struct.unpack_from('<%di' % n, buf, 44) + (count,)
                points = [project(lon, lat) for lon, lat in
                          struct.iter_unpack('<dd', buf[44 + n * 4:])]
                for a, b in zip(offsets, offsets[1:]):
                    yield points[a:b], route


def build(folder):
    rows = collections.defaultdict(list)
    markers = collections.defaultdict(list)
    for color, layer in zip((1, 0, 2, 3, 3), LAYERS):
        for points, route in shapes(folder, layer):
            if route:
                last = None
                for x, y in points:
                    if last is None or math.hypot(x-last[0], y-last[1]) >= 20:
                        markers[x // SIDE, y // SIDE].append((route, x, y))
                        last = x, y
            ys = [y for x, y in points]
            for row in range(min(ys) // SIDE, max(ys) // SIDE + 1):
                rows[row].append((color, points))
    cities = collections.defaultdict(list)
    with zipfile.ZipFile(folder / 'cities15000.zip') as z, z.open('cities15000.txt') as f:
        for line in f:
            fields = line.decode().split('\t')
            if fields[7] == 'PPLX':
                continue
            lat, lon = (round(float(x), 2) for x in fields[4:6])
            x, y = project(lon, lat)
            cities[x // SIDE, y // SIDE].append([fields[2], lat, lon, int(fields[14])])
    with zipfile.ZipFile('art/saver/weather.zip', 'w') as z:
        def write(name, data):
            z.writestr(zipfile.ZipInfo(name), data, compress_type=zipfile.ZIP_DEFLATED)
        for row in range(WORLD // SIDE):
            strip = pygame.Surface((WORLD, SIDE), depth=8)
            for color, points in rows[row]:
                path = [(x, y - row * SIDE) for x, y in points]
                if color < 2:
                    pygame.draw.polygon(strip, color, path)
                    pygame.draw.lines(strip, 4, True, path, 3)
                elif color == 3:
                    # The regional map needs a wider stroke after downsampling.
                    pygame.draw.lines(strip, 5, False, path, 5)
                    pygame.draw.lines(strip, color, False, path)
                else:
                    pygame.draw.lines(strip, color, False, path)
            for col in range(WORLD // SIDE):
                tile = strip.subsurface((col * SIDE, 0, SIDE, SIDE)).copy()
                raw = bytes(tile.get_buffer())
                key = '%d-%d' % (col, row)
                if raw.count(0) != len(raw):
                    write(key, raw)
                if (col, row) in markers:
                    write(key + '.roads', json.dumps(markers[col, row], separators=(',', ':')))
                if (col, row) in cities:
                    write(key + '.cities', json.dumps(cities[col, row], separators=(',', ':')))


if __name__ == '__main__':
    build(Path(sys.argv[1]))
