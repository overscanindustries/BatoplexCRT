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
CODES = (("TS", "T-Storm"), ("FZRA", "Frzg Rain"), ("FZFG", "Freezing Fog"),
         ("SN", "Snow"), ("PL", "Sleet"),
         ("RA", "Rain"), ("DZ", "Drizzle"), ("FG", "Fog"), ("BR", "Mist"), ("HZ", "Haze"))
SYMBOLS = {"Clear": "sunny", "Few Clouds": "partly", "Scattered": "partly", "Mostly Cldy": "cloudy",
           "Cloudy": "cloudy", "T-Storm": "storm", "Frzg Rain": "sleet", "Snow": "snow",
           "Sleet": "sleet", "Rain": "rain", "Drizzle": "drizzle",
           "Fog": "fog", "Freezing Fog": "fog", "Mist": "fog", "Haze": "fog"}


def _station_current(r, units, speed):
    """Convert the station readings to display units and visibility to meters."""
    temp, dew = r["temp"], r.get("dewp")
    gust = r.get("wgst")
    direction = r.get("wdir")
    current = dict(temperature_2m=temp*1.8+32 if units == "f" else temp,
                   wind_speed_10m=speed,
                   wind_direction_10m=direction if isinstance(direction, (int, float)) else None)
    if gust is not None:
        current["wind_gusts_10m"] = gust * (1.15078 if units == "f" else 1.852)
    if dew is not None and -120 <= dew <= temp <= 65:
        # Ratio of vapor pressure at the dewpoint to saturation at air temperature.
        current["relative_humidity_2m"] = 100 * math.exp(17.67*(dew/(243.5+dew)-temp/(243.5+temp)))
        current["dew_point_2m"] = dew*1.8+32 if units == "f" else dew
    visibility = str(r.get("visib"))
    if re.fullmatch(r"\d+(?:\.\d+)?\+?", visibility):
        current["visibility"] = float(visibility.rstrip("+")) * 1609.344
        current["visibility_unit"] = "m"
        current["visibility_plus"] = visibility.endswith("+")
    return current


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
        if not 0 <= time.time() - r["obsTime"] < 7200:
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
        current = _station_current(r, units, speed)
        ceiling = min((layer["base"] for layer in r.get("clouds") or []
                       if layer.get("cover") in ("BKN", "OVC", "VV", "OVX") and layer.get("base") is not None),
                      default=None)
        # The service can omit a zero tendency. Only an explicit 5a000 group confirms it.
        trend = r.get("presTend")
        remarks = (r.get("rawOb") or "").partition(" RMK ")[2]
        if trend is None and re.search(r"(?:^|\s)5[0-8]000(?:\s|$)", remarks):
            trend = 0
        report = dict(name=name, code=code, sky=condition, temp=round(current["temperature_2m"]), wind=wind,
                      lat=r["lat"], lon=r["lon"], time=r["obsTime"], ceiling=ceiling,
                      unlimited=r.get("cover") in ("CLR", "SKC", "FEW", "SCT"),
                      pressure=r.get("slp"), trend=trend, current=current)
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
    """Read normals, records and precipitation for a nearby station on the local date."""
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
    if not re.search(r"^CLI"+code+r"\s*$", body, re.M) or "CLIMATE SUMMARY FOR " + stamp not in body:
        return None
    climate = dict(date=str(day), station=code)
    for key, target in (("MAXIMUM", "high"), ("MINIMUM", "low")):
        # Observed temperature, local time, record, record year, normal.
        match = re.search(r"^ +"+key+r" +-?\d+R? +\d+:\d\d +[AP]M +(-?\d+) +(\d{4}) +(-?\d+)\b", body, re.M)
        if match:
            climate[target] = list(map(int, match.groups()))
    # Snowfall has a second MONTH TO DATE row. Only read the precipitation section.
    section = body.partition("PRECIPITATION (IN)")[2]
    for row in section.splitlines()[1:]:
        if not row.strip() or not row.startswith(" "):
            break
        match = re.match(r"\s+MONTH TO DATE\s+(\d+\.\d{2}|T)R?\s", row+" ")
        if match:
            climate["precipitation"] = match[1]
            break
    return climate if "precipitation" in climate or "high" in climate or "low" in climate else None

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
