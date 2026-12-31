"""Station observations, city forecasts and Almanac data. All requests run outside the display thread."""
import math
import re
import time
from datetime import date, datetime, timedelta, timezone

from . import tokens, weather, weathermap

PRODUCTS = "https://api.weather.gov/products/"
PHASES = "https://aa.usno.navy.mil/api/moon/phases/date"
SKIES = {"CLR": "Clear", "SKC": "Clear", "CAVOK": "Clear", "FEW": "Few Clouds",
         "SCT": "Scattered", "BKN": "Mostly Cldy", "OVC": "Cloudy"}
CODES = (("TS", "T-Storm"), ("FZRA", "Frzg Rain"), ("SN", "Snow"), ("PL", "Sleet"),
         ("RA", "Rain"), ("DZ", "Drizzle"), ("FG", "Fog"), ("BR", "Mist"), ("HZ", "Haze"))
SYMBOLS = {"Clear": "sunny", "Few Clouds": "partly", "Scattered": "partly", "Mostly Cldy": "cloudy",
           "Cloudy": "cloudy", "T-Storm": "storm", "Frzg Rain": "sleet", "Snow": "snow",
           "Sleet": "sleet", "Rain": "rain", "Drizzle": "drizzle", "Fog": "fog", "Mist": "fog", "Haze": "fog"}


def stations(place, units):
    """Use the same reporting stations for the table, regional symbols and radar IDs."""
    lat, lon = place["lat"], place["lon"]
    cos = max(.25, math.cos(math.radians(lat)))
    dx = 6 / cos
    box = (max(-90, lat - 4), max(-180, lon - dx), min(90, lat + 4), min(180, lon + dx))
    reports = weather._get("https://aviationweather.gov/api/data/metar",
                           {"bbox": ",".join("%.2f" % v for v in box), "format": "json"})
    result = {}
    for r in reports or []:
        if any(r.get(k) is None for k in ("lat", "lon", "temp", "obsTime")):
            continue
        if time.time() - r["obsTime"] > 7200:
            continue
        code = r.get("icaoId") or ""
        name = (r.get("name") or code).split(",")[0].split("/")[0].strip()
        name = re.sub(r" (Muni|Arpt|Rgnl|Intl|Municipal|International)$", "", name)
        if not name:
            continue
        condition = SKIES.get(r.get("cover"), "--")
        for tag, label in CODES:
            if tag in (r.get("wxString") or ""):
                condition = label
                break
        speed, direction = r.get("wspd"), r.get("wdir")
        if speed is not None:
            speed *= 1.15078 if units == "f" else 1.852
        wind = weather.wind_text(direction if isinstance(direction, (int, float)) else None, speed, units)
        temp = r["temp"] * 1.8 + 32 if units == "f" else r["temp"]
        ceiling = min((layer["base"] for layer in r.get("clouds") or []
                       if layer.get("cover") in ("BKN", "OVC", "VV") and layer.get("base") is not None),
                      default=None)
        report = dict(name=name, code=code, sky=condition, temp=round(temp), wind=wind,
                      lat=r["lat"], lon=r["lon"], time=r["obsTime"], ceiling=ceiling,
                      pressure=r.get("slp"), trend=r.get("presTend"))
        key = code or name
        if key not in result or result[key]["time"] < report["time"]:
            result[key] = report
    return sorted(result.values(), key=lambda r: math.hypot(lat-r["lat"], (lon-r["lon"])*cos))


def nearby(reports, name, limit=7):
    rows = {}
    for r in reports:
        key = r["name"].casefold()
        if key != name.casefold():
            rows.setdefault(key, (r["name"], r["temp"], r["sky"], r["wind"]))
        if len(rows) == limit:
            break
    # Select the closest stations before sorting the display by city.
    return [rows[key] for key in sorted(rows)]


def phases(day, zone):
    """Convert the Naval Observatory times from UTC before selecting local calendar dates."""
    data = weather._get(PHASES, {"date": str(day - timedelta(days=1)), "nump": 6})
    events = []
    for item in data["phasedata"]:
        d = date(item["year"], item["month"], item["day"])
        utc = datetime.fromisoformat(f"{d}T{item['time']}").replace(tzinfo=timezone.utc)
        local = utc.astimezone(zone).date()
        if local >= day:
            events.append((item["phase"].split()[0], str(local)))
    return events[:4]


def climate(place, reports, day):
    """Read normals and records only for a nearby US station and the requested date."""
    if place.get("country") != "US":
        return None
    cos = math.cos(math.radians(place["lat"]))
    station = next((r for r in reports if re.fullmatch("K[A-Z]{3}", r["code"]) and
                    math.hypot(place["lat"] - r["lat"], cos*(place["lon"] - r["lon"])) < .3), None)
    if not station:
        return None
    code = station["code"][1:]
    products = weather._get(PRODUCTS + "types/CLI/locations/" + code)["@graph"]
    if not products:
        return None
    body = weather._get(PRODUCTS + products[0]["id"])["productText"]
    stamp = f"{day:%B} {day.day} {day.year}".upper()
    if "CLI" + code not in body or "CLIMATE SUMMARY FOR " + stamp not in body:
        return None
    values = {}
    for key in ("MAXIMUM", "MINIMUM"):
        # Observed temperature, local time, record, record year, normal.
        match = re.search(r"^ +"+key+r" +-?\d+ +\d+:\d\d +[AP]M +(-?\d+) +(\d{4}) +(-?\d+) ", body, re.M)
        if not match:
            return None
        values[key] = list(map(int, match.groups()))
    return dict(date=str(day), station=code, high=values["MAXIMUM"], low=values["MINIMUM"])

# The late 1993 rotation included Phoenix in place of Hartford.
TRAVEL = (
    ("Atlanta", 33.75, -84.39), ("Boston", 42.36, -71.06), ("Chicago", 41.88, -87.63),
    ("Cleveland", 41.50, -81.69), ("Dallas", 32.78, -96.80), ("Denver", 39.74, -104.99),
    ("Detroit", 42.33, -83.05), ("Houston", 29.76, -95.37), ("Indianapolis", 39.77, -86.16),
    ("Los Angeles", 34.05, -118.24), ("Miami", 25.76, -80.19), ("Minneapolis", 44.98, -93.27),
    ("New York", 40.71, -74.01), ("Norfolk", 36.85, -76.29), ("Orlando", 28.54, -81.38),
    ("Philadelphia", 39.95, -75.16), ("Phoenix", 33.45, -112.07), ("Pittsburgh", 40.44, -80.00),
    ("St. Louis", 38.63, -90.20), ("San Francisco", 37.77, -122.42), ("Seattle", 47.61, -122.33),
    ("Syracuse", 43.05, -76.15), ("Tampa", 27.95, -82.46), ("Washington", 38.91, -77.04),
)


def outlook(place, units):
    """Fetch all daily forecasts together. Match dates in each destination's local time."""
    area = weathermap.Area(place, (tokens.CANVAS_W, tokens.WEATHER["regional_height"]), regional=True)
    points = TRAVEL + tuple(area.destinations())
    query = {"latitude": ",".join(str(lat) for _, lat, _ in points),
             "longitude": ",".join(str(lon) for _, _, lon in points),
             "timezone": "auto", "forecast_days": 3,
             "daily": "weather_code,temperature_2m_min,temperature_2m_max",
             "temperature_unit": "fahrenheit" if units == "f" else "celsius"}
    reports = weather._get(weather.FORECAST, query)
    if not isinstance(reports, list) or len(reports) != len(points):
        return None
    days = {}
    for index, (point, report) in enumerate(zip(points, reports)):
        daily = (report or {}).get("daily") or {}
        columns = ("time", "weather_code", "temperature_2m_min", "temperature_2m_max")
        for day, code, low, high in zip(*(daily.get(k) or [] for k in columns)):
            if code not in weather.WMO or low is None or high is None:
                continue
            group = days.setdefault(day, {"travel": [], "region": []})
            group["travel" if index < len(TRAVEL) else "region"].append(
                (*point, weather.sky(code)[1], round(low), round(high)))
    return days
