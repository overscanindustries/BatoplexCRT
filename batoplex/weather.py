"""Weather reports for the screensaver. Requests use no Plex credentials.

The selected place determines the forecast, station search area and radar tiles.
See docs/configuration.md for service and location details.
"""
import json
import math
import os
import time
import urllib.parse
import urllib.request
from collections import Counter
from datetime import datetime, timedelta

from . import config, log

L = log.get("weather")

GEOIP = "https://plex.tv/api/v2/geoip"
GEOCODE = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST = "https://api.open-meteo.com/v1/forecast"
TIMEOUT_S = 5
FRESH_S = 30 * 60
SHOW_S = 6 * 3600              # older data: the No data page
GEOIP_S = 24 * 3600
RETRY_S = (60, 120, 300, 900)  # after a failure; then each 15 minutes
HPA_PER_INHG = 33.8638866667
FAHRENHEIT = {"US", "PR", "GU", "VI", "AS", "MP", "UM", "BS", "BZ", "KY", "LR", "PW", "FM", "MH"}
CURRENT = ("temperature_2m,relative_humidity_2m,apparent_temperature,weather_code,"
           "wind_speed_10m,wind_direction_10m,wind_gusts_10m,pressure_msl,dew_point_2m,is_day,visibility")
HOURLY = ("temperature_2m,precipitation_probability,weather_code,"
          "wind_speed_10m,wind_direction_10m,is_day")
DAILY = ("weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,"
         "sunrise,sunset")

# WMO weather code -> (sky text, icon). Icons: sunny, clear (night), partly, cloudy, fog,
# drizzle, rain, heavy, snow, sleet, storm, showers.
WMO = {
    0: ("Sunny", "sunny"), 1: ("Mostly Sunny", "partly"), 2: ("Partly Cloudy", "partly"),
    3: ("Cloudy", "cloudy"), 45: ("Fog", "fog"), 48: ("Freezing Fog", "fog"),
    51: ("Light Drizzle", "drizzle"), 53: ("Drizzle", "drizzle"), 55: ("Heavy Drizzle", "drizzle"),
    56: ("Freezing Drizzle", "sleet"), 57: ("Freezing Drizzle", "sleet"),
    61: ("Light Rain", "rain"), 63: ("Rain", "rain"), 65: ("Heavy Rain", "heavy"),
    66: ("Freezing Rain", "sleet"), 67: ("Freezing Rain", "sleet"),
    71: ("Light Snow", "snow"), 73: ("Snow", "snow"), 75: ("Heavy Snow", "snow"),
    77: ("Snow Grains", "snow"), 80: ("Showers", "showers"), 81: ("Showers", "showers"),
    82: ("Heavy Showers", "heavy"), 85: ("Snow Showers", "snow"), 86: ("Snow Showers", "snow"),
    95: ("Thunderstorm", "storm"), 96: ("Storm & Hail", "storm"), 99: ("Storm & Hail", "storm"),
}
COMPASS = ("N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
           "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW")


def sky(code, day=True):
    """(text, icon) of a WMO code; at night Sunny is Clear."""
    text, ic = WMO.get(int(code or 0), ("Cloudy", "cloudy"))
    if not day and ic in ("sunny", "partly"):
        text = {"Sunny": "Clear", "Mostly Sunny": "Mostly Clear"}.get(text, text)
        ic = "clear" if ic == "sunny" else "partly_night"
    return text, ic


def units_for(country):
    return "f" if (country or "").upper() in FAHRENHEIT else "c"


def wind_text(deg, speed, units):
    if speed is None or speed < 0:
        return "--"
    if speed < 1:
        return "Calm"
    d = COMPASS[int((deg + 11.25) // 22.5) % 16] if deg is not None and 0 <= deg <= 360 else "VRB"
    unit = "mph" if units == "f" else "km/h"
    return "%s %d %s" % (d, round(speed), unit)


def temperature_index(current, units):
    """Use the National Weather Service formulas in degrees Fahrenheit and mph."""
    t = current.get("temperature_2m")
    wind = current.get("wind_speed_10m")
    rh = current.get("relative_humidity_2m")
    if t is None:
        return None
    if units == "c":
        t = t*1.8 + 32
        if wind is not None:
            wind /= 1.609344
    if t <= 50 and wind is not None and wind > 3:
        label = "Wind Chill"
        value = 35.74 + .6215*t + (.4275*t-35.75)*wind**.16
    elif rh is not None and 0 <= rh <= 100 and (t + .5*(t+61+(t-68)*1.2+rh*.094))/2 >= 80:
        # Rothfusz regression with the dry and humid adjustments.
        label = "Heat Index"
        value = (-42.379 + 2.04901523*t + 10.14333127*rh - .22475541*t*rh
                 - .00683783*t*t - .05481717*rh*rh + .00122874*t*t*rh
                 + .00085282*t*rh*rh - .00000199*t*t*rh*rh)
        if rh < 13 and 80 <= t <= 112:
            value -= (13-rh)/4 * math.sqrt((17-abs(t-95))/17)
        elif rh > 85 and 80 <= t <= 87:
            value += (rh-85)/10 * (87-t)/5
    else:
        return None
    return label, round(value if units == "f" else (value-32)/1.8)


# ------------------------------------------------------------ network
def _get(url, params=None, opener=None):
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": "BatoplexCRT/%s" % config.VERSION,
                                               "Accept": "application/json"})
    op = opener or urllib.request.build_opener()
    with op.open(req, timeout=TIMEOUT_S) as r:
        return json.loads(r.read().decode("utf-8"))


def locate(opener=None):
    """The place of the box's IP: {name, lat, lon, country}; None when not known."""
    d = _get(GEOIP, opener=opener)
    coords = (d.get("coordinates") or "").split(",")
    if len(coords) != 2:
        return None
    sub = d.get("subdivisions") or ""
    name = d.get("city") or sub or d.get("country") or ""
    return {"name": name, "lat": round(float(coords[0]), 2), "lon": round(float(coords[1]), 2),
            "country": d.get("code") or "", "region": sub}


def geocode(text, country=None, opener=None):
    """Places for a typed ZIP code or city: [{name, region, country, lat, lon}] (5 at most).
    A ZIP of digits only is looked up in the last known country."""
    q = {"name": text.strip(), "count": 5, "language": "en", "format": "json"}
    if text.strip().isdigit() and country:
        q["countryCode"] = country
    d = _get(GEOCODE, q, opener)
    out = []
    for r in d.get("results") or []:
        out.append({"name": r.get("name") or "", "region": r.get("admin1") or "",
                    "country": r.get("country_code") or "",
                    "lat": round(float(r["latitude"]), 2), "lon": round(float(r["longitude"]), 2)})
    return out


def fetch(place, units, opener=None):
    """The forecast reply for a place, in the units ("f" or "c")."""
    q = {"latitude": place["lat"], "longitude": place["lon"], "current": CURRENT,
         "hourly": HOURLY, "daily": DAILY, "timezone": "auto", "forecast_days": 4}
    if units == "f":
        q.update(temperature_unit="fahrenheit", wind_speed_unit="mph",
                 precipitation_unit="inch")
    else:
        q.update(wind_speed_unit="kmh")
    return _get(FORECAST, q, opener)


# ------------------------------------------------------------ cache
def cache_path():
    return os.path.join(config.data_dir(), "weather.json")


def load_cache(path=None):
    try:
        with open(path or cache_path()) as f:
            data = json.load(f)
            return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_cache(d, path=None):
    try:
        config.atomic_write(path or cache_path(), json.dumps(d), fsync=False)
    except OSError as e:
        L.info("weather cache not saved: %s", e)


def retry_s(fails):
    return RETRY_S[min(fails, len(RETRY_S)) - 1] if fails else 0


# ------------------------------------------------------------ text
def _day_name(iso):
    t = time.strptime(iso, "%Y-%m-%d")
    return time.strftime("%A", t)


def _period(title, records, units):
    """Use sustained changes in the hourly outlook to describe the part of day."""
    def values(key):
        return [r[key] for r in records if r.get(key) is not None]

    phrases = []
    day = bool(records[0].get("is_day", 1))
    samples = [r for r in records if r.get("weather_code") in WMO]
    codes = [r["weather_code"] for r in samples]
    if codes:
        middle = len(codes)//2
        first = Counter(codes[:max(1, middle)]).most_common(1)[0][0]
        last = Counter(codes[middle:]).most_common(1)[0][0]
        if len(codes) >= 4 and codes[-2] == codes[-1] and (not day or last == first):
            last = codes[-1]
        early, late = sky(first, day)[0], sky(last, day)[0]
        if len(codes) >= 4 and early != late:
            changed = next(r for r in samples[middle:] if r["weather_code"] == last)
            hour = datetime.fromisoformat(changed["time"]).hour
            when = ("toward daybreak" if not day and 4 <= hour < 10 else
                    "after midnight" if hour < 6 else "in the morning" if hour < 12 else
                    "in the afternoon" if hour < 18 else "in the evening")
            if late == "Fog":
                condition = f"{early} early. Areas of fog developing {when}."
            elif early == "Fog":
                condition = f"Areas of fog early. {late} {when}."
            else:
                condition = f"{early} early, then {late.lower()} {when}."
        else:
            condition = sky(Counter(codes).most_common(1)[0][0], day)[0] + "."
        phrases.append(condition)
    pop = [p for p in values("precipitation_probability") if 0 <= p <= 100]
    if pop and max(pop) >= 20:
        phrases.append("Chance of precipitation %d percent." % round(max(pop)))
    temps = values("temperature_2m")
    if temps:
        value = round(max(temps) if day else min(temps))
        if units == "f" and value >= 10:
            part = ("lower" if value % 10 < 4 else "mid" if value % 10 < 7 else "upper")
            phrases.append(f"{'Highs' if day else 'Lows'} in the {part} {value//10*10}s.")
        else:
            phrases.append(f"{'High' if day else 'Low'} near {value}.")
    winds = [v for v in values("wind_speed_10m") if v >= 0]
    if winds:
        names = ("North", "Northeast", "East", "Southeast", "South", "Southwest", "West", "Northwest")
        directions = [names[int((d + 22.5) // 45) % 8] for d in values("wind_direction_10m") if 0 <= d <= 360]
        direction = Counter(directions).most_common(1)[0][0] + " " if directions else ""
        low, high = round(min(winds)), round(max(winds))
        speed = str(high) if high == low else "%d to %d" % (low, high)
        if high == 0:
            phrases.append("Calm.")
        elif high <= (5 if units == "f" else 8):
            phrases.append("Light %swinds." % direction.lower())
        else:
            label = direction + "winds" if direction else "Winds"
            phrases.append("%s %s %s." % (label, speed, "mph" if units == "f" else "km/h"))
    return title, " ".join(phrases)


def forecast_pages(reply, units):
    """Group the next 36 hours by daylight at the selected location."""
    hourly = reply.get("hourly") or {}
    times = hourly.get("time") or []
    stamp = (reply.get("current") or {}).get("time")
    if not stamp or not times:
        return []
    start = datetime.fromisoformat(stamp)
    groups = []
    for i, iso in enumerate(times):
        dt = datetime.fromisoformat(iso)
        if not start <= dt < start + timedelta(hours=36):
            continue
        record = {key: seq[i] for key, seq in hourly.items() if isinstance(seq, list) and i < len(seq)}
        day = record.get("is_day")
        if day is None:
            day = record["is_day"] = 6 <= dt.hour < 18
        if not groups or groups[-1][1][-1]["is_day"] != day:
            title = dt.strftime("%A") if day else dt.strftime("%A Night")
            if dt.date() == start.date() or (not groups and not day):
                title = "Today" if day else ("Overnight" if dt.hour < 12 else "Tonight")
            groups.append((title, []))
        groups[-1][1].append(record)
    if len(groups) == 1:  # Polar day or night.
        title, records = groups[0]
        half = len(records) // 2
        groups = [(title, records[:half]), ("Later", records[half:])]
    periods = [_period(title, records, units) for title, records in groups if records]
    periods = [p for p in periods if p[1]]
    # Let the longer narrative occupy its own page.
    mid = (len(periods) + 1) // 2
    if len(periods) == 3 and len(periods[0][1]) > len(periods[-1][1]):
        mid = 1
    return [page for page in (periods[:mid], periods[mid:]) if page]


def local_forecast(reply):
    """Three short forecast texts, 1990s local-forecast style: [(title, text)]."""
    d = reply.get("daily") or {}
    cur = reply.get("current") or {}
    days = d.get("time") or []
    if len(days) < 3 or any(len(d.get(k) or []) < 2 for k in
                            ("weather_code", "temperature_2m_max", "temperature_2m_min")):
        return []
    out = []
    day = bool(cur.get("is_day", 1))
    order = [("Today", 0, "max"), ("Tonight", 0, "min"), ("Tomorrow", 1, "max")] if day else \
        [("Tonight", 0, "min"), ("Tomorrow", 1, "max"), ("Tomorrow Night", 1, "min")]
    for title, k, which in order:
        t = d["temperature_2m_%s" % which][k]
        if t is None or d["weather_code"][k] is None:
            continue
        text, _ic = sky(d["weather_code"][k], which == "max")
        chances = d.get("precipitation_probability_max") or []
        pop = (chances[k] or 0) if len(chances) > k else 0
        line = "%s. %s %d." % (text, "High" if which == "max" else "Low", round(t))
        if pop >= 30:
            line += " Chance of precipitation %d percent." % (round(pop / 10.0) * 10)
        out.append((title, line))
    return out


def extended(reply):
    """The next three days: [(day name, sky text, icon, high, low)]."""
    d = reply.get("daily") or {}
    days = d.get("time") or []
    out = []
    for k in range(1, min(4, len(days))):
        if any(len(d.get(key) or []) <= k or d[key][k] is None
               for key in ("weather_code", "temperature_2m_max", "temperature_2m_min")):
            continue
        text, ic = sky(d["weather_code"][k])
        out.append((_day_name(days[k])[:3].upper(), text, ic,
                    round(d["temperature_2m_max"][k]), round(d["temperature_2m_min"][k])))
    return out


GRID = (7, 5)                  # columns, rows
GRID_STEP = 0.3                # degrees of latitude between rows (about 33 km)
GRID_HOURS = 6


def fetch_grid(place, units, opener=None):
    """The precipitation forecast for the next hours on a grid around the place, in one call:
    {"hours": ["2 PM", ...], "cells": [rows][cols][hours]} (inch or mm)."""
    cols, rows = GRID
    dlon = GRID_STEP / max(0.2, math.cos(math.radians(place["lat"])))
    lats, lons = [], []
    for r in range(rows):
        for c in range(cols):
            lats.append(round(place["lat"] + (rows // 2 - r) * GRID_STEP, 2))
            lons.append(round(place["lon"] + (c - cols // 2) * dlon * 0.75, 2))
    q = {"latitude": ",".join(map(str, lats)), "longitude": ",".join(map(str, lons)),
         "hourly": "precipitation", "forecast_hours": GRID_HOURS, "timezone": "auto"}
    if units == "f":
        q["precipitation_unit"] = "inch"
    d = _get(FORECAST, q, opener)
    if isinstance(d, dict):
        d = [d]
    cells = [[None] * cols for _ in range(rows)]
    for i, loc in enumerate(d[:rows * cols]):
        cells[i // cols][i % cols] = (loc.get("hourly") or {}).get("precipitation") or []
    times = ((d[0].get("hourly") or {}).get("time") or [])[:GRID_HOURS] if d else []
    hours = [time.strftime("%I %p", time.strptime(t, "%Y-%m-%dT%H:%M")).lstrip("0")
             for t in times]
    return {"hours": hours, "cells": cells}


# Radar-style levels of one hour's amount (mm): 0 = none, then 1 (light) to 6 (heavy).
LEVELS_MM = (0.1, 0.5, 2.0, 5.0, 10.0, 20.0)
NO_SAMPLE = len(LEVELS_MM) + 1


def grid_frames(grid, units, nx, ny):
    """Return one frame per hour. None means that the entire hour has no samples."""
    def blend(a, b, weight):
        # An exact sample remains valid even if the adjacent sample is missing.
        if weight == 0:
            return a
        if weight == 1:
            return b
        if a is None or b is None:
            return None
        return a + (b - a) * weight

    cells = grid["cells"]
    rows, cols = len(cells), len(cells[0])
    k_mm = 25.4 if units == "f" else 1.0
    out = []
    for k in range(len(grid["hours"])):
        values = [[a[k] if a and k < len(a) else None for a in row] for row in cells]
        if not any(v is not None for row in values for v in row):
            out.append(None)
            continue
        buf = bytearray(nx * ny)
        for j in range(ny):
            fy = j / (ny - 1) * (rows - 1)
            r0 = min(rows - 2, int(fy))
            wy = fy - r0
            row = [blend(a, b, wy) for a, b in zip(values[r0], values[r0 + 1])]
            for i in range(nx):
                fx = i / (nx - 1) * (cols - 1)
                c0 = min(cols - 2, int(fx))
                wx = fx - c0
                val = blend(row[c0], row[c0 + 1], wx)
                if val is None:
                    buf[j * nx + i] = NO_SAMPLE
                    continue
                val *= k_mm
                lv = 0
                for lim in LEVELS_MM:
                    if val >= lim:
                        lv += 1
                buf[j * nx + i] = lv
        out.append(bytes(buf))
    return out
