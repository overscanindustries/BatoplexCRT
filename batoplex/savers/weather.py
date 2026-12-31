"""Local Weather. A local forecast with optional travel and regional forecasts."""
import math
import threading
import time
from collections import deque
from datetime import date, datetime, timedelta

import pygame

from .. import draw, lineup, log, schedule, tokens, weather, weatherdata, weathermap
from ..tokens import WEATHER as W
from . import Orbit
from .weatherart import (
    ANIMATED,
    GOLD,
    WHITE,
    card,
    frame,
    gradient,
    icon,
    lunar,
    shield,
    station,
)
from .weatherfont import measure, text

L = log.get("weather")
PAGE_S, TRAVEL_S = 15, 45
HOLD_S, ROW_S, SCROLL_FPS = 4, 1.5, 60
# Eight television fields per palette step. Seven steps complete a cycle.
PALETTE_HZ = 60 / 8
TITLES = {"current": ("Current", "Conditions"), "regional": ("Regional", "Observations"),
          "local": ("Local Forecast",), "later": ("Local Forecast",),
          "extended": ("Extended Forecast",), "radar": ("Local", "Radar"),
          "precip": ("Precipitation", "Forecast"), "none": ("Local Forecast",),
          "travel": ("Travel Forecast",), "outlook": ("Forecast for",),
          "latest": ("Latest", "Observations"), "almanac": ("Almanac",)}


def radar_index(count, age):
    """Show the latest scan first. Play three sweeps and hold the last scan."""
    last = count-1
    sweep, step = divmod(int(age*1000) // 350, 4+last)
    return last if sweep >= 3 or step < 4 else step-4


class Crawl:
    """Keep visible sentences intact. New reports enter at the right edge."""

    def __init__(self, size):
        self.width, self.height = size
        self.visible = deque()
        self.offset = -W["crawl_fade"]
        self.next = 0
        self.tick = None
        self.layer = pygame.Surface(size, pygame.SRCALPHA)
        fade = W["crawl_fade"]
        self.mask = pygame.Surface((fade, self.height), pygame.SRCALPHA)
        for x in range(fade):
            self.mask.fill((255, 255, 255, round(255*x/(fade-1))), (x, 0, 1, self.height))
        self.reverse = pygame.transform.flip(self.mask, True, False)

    def _strip(self, message):
        size, aspect = W["crawl_size"], W["crawl_aspect"]
        width = measure(message, size, aspect) + 4
        strip = pygame.Surface((width + W["crawl_gap"], self.height), pygame.SRCALPHA)
        text(strip, message, size, 0, self.height//2, width, WHITE, "left", aspect)
        return strip

    def advance(self, now, lines):
        # Derive position from the field clock. A delayed frame cannot slow the crawl.
        tick = round(now * W["crawl_speed"])
        if self.tick == tick:
            return False
        if self.tick is not None:
            self.offset += max(0, tick-self.tick)
        self.tick = tick
        while self.visible and self.offset >= self.visible[0].get_width():
            self.offset -= self.visible.popleft().get_width()
        if not self.visible and self.offset > 0:
            self.offset = 0
        right = sum(item.get_width() for item in self.visible) - self.offset
        while right < self.width:
            strip = self._strip(lines[self.next % len(lines)])
            self.visible.append(strip)
            self.next = (self.next+1) % len(lines)
            right += strip.get_width()
        return True

    def draw(self, s, rect):
        self.layer.fill((0, 0, 0, 0))
        x = -self.offset
        for strip in self.visible:
            self.layer.blit(strip, (x, 0))
            x += strip.get_width()
        self.layer.blit(self.mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        self.layer.blit(self.reverse, (self.width-W["crawl_fade"], 0), special_flags=pygame.BLEND_RGBA_MULT)
        s.blit(self.layer, rect)


class Saver:
    prefiltered = False

    def __init__(self, host, opts):
        self.host, self.opts, self.app = host, opts, host.app
        self.orbit = Orbit()
        # The drawing surface extends on the right and bottom. Orbit shifts it up and left.
        pad = W["orbit"]
        self.off = (-pad, -pad)
        self.safe = host.area.inflate(-2*pad, -2*pad).move(pad, pad)
        self.safe = self.safe.clip(pygame.Rect(W["safe"]))
        a = self.safe
        self.header = pygame.Rect(a.x, a.y, a.w, W["header"])
        self.logo = pygame.Rect(a.x + W["logo_inset"], a.y, *W["logo"])
        self.clock = pygame.Rect(0, a.y, W["clock_width"], self.header.h)
        self.clock.right = a.right - min(W["clock_inset"], max(12, a.w-510))
        self.title = self.header.copy()
        self.title.left = self.logo.right + W["title_gap"]
        self.title.width = self.clock.left - self.title.left - W["column_gap"]
        self.footer = pygame.Rect(a.x, a.bottom - W["footer"], a.w, W["footer"])
        panel = pygame.Rect(a.x + W["panel_left"], self.header.bottom,
                            a.w - W["panel_left"] - W["panel_right"], self.footer.y - self.header.bottom)
        self.body = panel.inflate(-2 * tokens.INSET, -2 * tokens.INSET)
        self.panel = panel
        self.frame = frame(self.header, panel, self.footer, self.logo)
        self.reply, self.grid, self.place, self.units = None, None, None, "f"
        self.fails, self.next_try, self.loading = 0, 0.0, False
        self.closed = self.allow_inset_fetch = self.updating_map = False
        self.map_retry = 0
        self.pages, self.page, self.started = ["none"], 0, None
        self.observations = []
        self.station_expires = None
        self.report_date = None
        self.outlook = None
        self.zone = lineup.box_zone()
        self.cached = None
        self.band_r = self.live = None
        self.crawl = Crawl(self.footer.size)
        self.sec, self.phase = int(time.time()), 0
        self._load_cached()

    def _safe_bounds(self):
        r = self.safe
        return r.left, r.top, r.right, r.bottom

    def _units(self, country):
        u = self.opts.get("units", "auto")
        return weather.units_for(country) if u == "auto" else u

    def _load_cached(self):
        self.fetched = 0
        c = weather.load_cache()
        rep = c.get("reply")
        stamp = c.get("time")
        if (not rep or not isinstance(stamp, (int, float)) or time.time() - stamp >= weather.SHOW_S
                or c.get("key") != self._key(c.get("place"))):
            return
        self._accept(c.get("place"), c.get("units", "f"), rep, c.get("grid"), stamp)

    def _key(self, place):
        """The options a cached reply was made for: another place or units fetch again."""
        mode = self.opts.get("place", "auto")
        where = (self.opts.get("where") or {}) if mode == "custom" else {}
        if not place:
            return None
        return "v2|%s|%s|%s,%s" % (mode, self.opts.get("units", "auto"), where.get("lat"), where.get("lon"))

    def _want(self, now):
        if self.opts.get("place") == "custom" and not self.opts.get("where"):
            return False
        if self.host.inset:
            if self.allow_inset_fetch and not self.loading:
                self.allow_inset_fetch = False
                return True
            return False                  # a preview box: the cache only, no requests
        if self.loading or now < self.next_try:
            return False
        return time.time() - self.fetched >= weather.FRESH_S

    def _start_fetch(self):
        self.loading = True
        opts = dict(self.opts)
        app = self.app

        def work():
            res = None
            try:
                if opts.get("place") == "custom":
                    place = opts.get("where")
                else:
                    place = None
                    c = weather.load_cache()
                    g = c.get("geoip")
                    if g and time.time() - c.get("geoip_t", 0) < weather.GEOIP_S:
                        place = g
                    else:
                        place = weather.locate()
                        if place and getattr(app, "post", None):
                            app.post(lambda: self._save_location(place))
                if not place:
                    raise ValueError("no place")
                units = self._units(place.get("country"))
                rep = weather.fetch(place, units)
                res = (place, units, rep, None)
            except Exception as e:
                L.info("weather failed: %s", e)
            if getattr(app, "post", None):
                app.post(lambda: self._fetched(res))
        threading.Thread(target=work, daemon=True).start()

    def _save_location(self, place):
        # A later preview may have replaced the cached forecast during the lookup.
        if not self.closed:
            c = weather.load_cache()
            c.update(geoip=place, geoip_t=time.time())
            weather.save_cache(c)

    def _save(self):
        c = weather.load_cache()
        c.update(reply=self.reply, grid=self.grid, place=self.place, units=self.units,
                 time=self.fetched, key=self._key(self.place))
        weather.save_cache(c)

    def _fetched(self, res):
        if self.closed:
            return
        self.loading = False
        self.cached = None
        if res is None or not self._accept(*res, time.time()):
            self.fails += 1
            self.next_try = time.monotonic() + weather.retry_s(self.fails)
            return
        self.fails = self.next_try = self.map_retry = 0
        self._save()

    def _accept(self, place, units, reply, grid, stamp):
        # Parse the report before replacing a usable forecast or updating the cache.
        try:
            forecast = self._parse_forecast(reply, units)
        except (TypeError, ValueError, AttributeError, OverflowError) as e:
            L.info("invalid forecast: %s", e)
            return False
        if place == self.place and self.reply and units == self.units:
            for key in ("stations", "stations_at", "phases", "climate", "almanac_at", "radar",
                        "outlook", "outlook_at"):
                if self.reply.get(key):
                    reply.setdefault(key, self.reply[key])
        self.place, self.units, self.reply, self.grid = place, units, reply, grid
        self.fetched = stamp
        self._pages(forecast)
        return True

    def _supplement(self):
        """Keep the local forecast available while the station and radar requests run."""
        self.updating_map = True
        place, units, reply = self.place, self.units, self.reply
        zone = self.zone
        today = datetime.now(zone).date()

        def work():
            rows, radar, grid = None, None, None
            if time.time() - reply.get("stations_at", 0) >= weather.FRESH_S:
                try:
                    rows = weatherdata.stations(place, units)
                except Exception as e:
                    L.info("regional observations unavailable: %s", e)
            if self.closed:
                return
            if rows is not None:
                def stations():
                    if not self.closed and self.reply is reply:
                        reply.update(stations=rows, stations_at=time.time())
                        self.observations = self._observations()
                        self.cached = None
                self.app.post(stations)
            try:
                radar = weathermap.radar(place, reply.get("radar"))
            except Exception as e:
                L.info("radar unavailable: %s", e)
            if not radar and not self.closed:
                try:
                    grid = weather.fetch_grid(place, units)
                except Exception as e:
                    L.info("precipitation unavailable: %s", e)

            extra = {}
            if not self.closed and time.time() - reply.get("almanac_at", 0) >= 3600:
                extra["almanac_at"] = time.time()
                events = reply.get("phases") or []
                if not events or events[0][1] < str(today):
                    try:
                        extra["phases"] = weatherdata.phases(today, zone)
                    except Exception as e:
                        L.info("moon phases unavailable: %s", e)
                if place.get("country") == "US":
                    try:
                        extra["climate"] = weatherdata.climate(place, rows or reply.get("stations", []), today)
                    except Exception as e:
                        L.info("climate report unavailable: %s", e)

            if (not self.closed and place.get("country") == "US"
                    and time.time() - reply.get("outlook_at", 0) >= 3600):
                try:
                    outlook = weatherdata.outlook(place, units)
                    if outlook:
                        extra.update(outlook=outlook, outlook_at=time.time())
                except Exception as e:
                    L.info("city forecasts unavailable: %s", e)

            def done():
                self.updating_map = False
                if self.closed or self.reply is not reply:
                    return

                reply.update(extra)
                if radar:
                    reply["radar"] = radar
                if grid:
                    self.grid = grid
                self.map_retry = time.monotonic() + weathermap.RADAR_S
                self._save()
                self._pages()
            self.app.post(done)

        threading.Thread(target=work, daemon=True).start()

    @staticmethod
    def _parse_forecast(reply, units):
        # Validate the readings before replacing the report used by the display.
        current = reply.get("current") or {}
        readings = [current.get(key) for key in weather.CURRENT.split(",")]
        for value in readings:
            if value is not None and not math.isfinite(value):
                raise ValueError("Invalid current reading")
        if not isinstance(reply.get("current_units") or {}, dict):
            raise ValueError("Invalid measurement units")
        if not isinstance(reply.get("timezone") or "", str):
            raise ValueError("Invalid time zone")
        # The almanac reads these dates later, when its page becomes visible.
        daily = reply.get("daily") or {}
        for stamp in daily.get("time") or []:
            date.fromisoformat(stamp)
        for key in ("sunrise", "sunset"):
            for stamp in daily.get(key) or []:
                if stamp is not None:
                    datetime.fromisoformat(stamp)
        periods = weather.forecast_pages(reply, units)
        if not periods:
            local = weather.local_forecast(reply)
            periods = [local[:2], local[2:]]
        days = weather.extended(reply)
        if not any(value is not None for value in readings) and not any(periods) and not days:
            raise ValueError("Empty weather report")
        return periods, days

    def _pages(self, forecast=None):
        if self.pages == ["none"]:
            self.started = None
        self.cached = None
        tz = self.reply.get("timezone")
        self.zone = schedule.zone(tz) if tz else lineup.box_zone()
        self.periods, self.days = forecast or self._parse_forecast(self.reply, self.units)
        self.observations = self._observations()
        # Once a travel forecast starts, keep the selected date and lineup to the end.
        if self.pages[self.page] not in ("travel", "outlook", "radar", "precip") or self.started is None:
            self._lineup()
        self.pages[-1] = "radar" if self._fresh(self.reply.get("radar") or {}) else "precip"

    def _lineup(self):
        self.pages = ["current", "latest", "regional", "local", "later", "extended", "almanac",
                      self.pages[-1]]
        self.outlook = None
        if time.time()-self.reply.get("outlook_at", 0) >= weather.SHOW_S:
            return
        local = datetime.fromtimestamp(time.time(), self.zone)
        day = local.date() + timedelta(days=int(local.hour >= 12))
        cities = (self.reply.get("outlook") or {}).get(str(day)) or {}
        daily = self.reply.get("daily") or {}
        dates = daily.get("time") or []
        if (len(cities.get("travel", [])) < 12 or len(cities.get("region", [])) < 3
                or str(day) not in dates):
            return
        i = dates.index(str(day))
        highs, codes = daily.get("temperature_2m_max") or [], daily.get("weather_code") or []
        if i >= min(len(highs), len(codes)) or highs[i] is None or codes[i] is None:
            return
        self.outlook = cities
        self.forecast_day = day.strftime("%A")
        self.local_high = str(round(highs[i])), weather.sky(codes[i])[1]
        self.pages[-1:-1] = ["travel", "outlook"]

    def _position(self, now):
        elapsed = max(0, now - self.started)
        duration = len(self.pages)*PAGE_S + (TRAVEL_S-PAGE_S if self.outlook else 0)
        if elapsed >= duration:
            elapsed %= duration
            self.started = now-elapsed
            if self.reply:
                self._lineup()
                self.cached = None
        for index, name in enumerate(self.pages):
            length = TRAVEL_S if name == "travel" else PAGE_S
            if elapsed < length:
                return index, elapsed
            elapsed -= length
        return 0, 0

    @staticmethod
    def _fresh(radar):
        return bool(radar.get("frames") and radar.get("height") == weathermap.SIZE[1] and
                    time.time() - radar["frames"][-1][0] < weathermap.MAX_AGE)

    def set_items(self, items):
        pass

    def first_box(self):
        return None

    def close(self):
        self.closed = True

    def band(self):
        return self.band_r

    def update(self, t, now):
        if self.closed:
            return False
        if self.reply and time.time() - self.fetched >= weather.SHOW_S:
            self.reply, self.cached, self.observations = None, None, []
            self.pages, self.page, self.outlook = ["none"], 0, None
            self.crawl = Crawl(self.footer.size)
        if self._want(time.monotonic()):
            self._start_fetch()
            if not self.reply:
                self.cached = None
        sec = int(time.time())
        if self.reply and sec != self.sec:
            if ((self.station_expires is not None and sec >= self.station_expires)
                    or datetime.fromtimestamp(sec, self.zone).date() != self.report_date):
                self.observations = self._observations()
                self.cached = None
        if self.reply:
            radar = self.reply.get("radar") or {}
            if self.pages[-1] == "radar" and not self._fresh(radar):
                self.pages[-1] = "precip"
                self.cached = None
            due = time.time() - radar.get("time", 0) >= weathermap.RADAR_S
            if (due and time.monotonic() >= self.map_retry and not self.host.inset
                    and not self.loading and not self.updating_map):
                self._supplement()
        if self.started is None:
            self.started = now
        page, age = self._position(now)
        off = tuple(2 * (d - W["orbit"]) for d in self.orbit.at(t))
        if page != self.page:
            self.cached = None
        changed = self.cached is None or off != self.off
        self.page, self.off = page, off
        name = self.pages[page]
        radar_page = name == "radar"
        if name in ("latest", "travel"):
            hold = 3 if name == "travel" else HOLD_S
            phase = round(max(0, age-hold) * SCROLL_FPS)
            if self.cached is not None:
                phase = min(phase, self.scroll_end)
        elif radar_page:
            phase = radar_index(len(self.reply["radar"]["frames"]), age)
        elif name == "precip":
            phase = int(age * 2)
        else:
            phase = int(age * PALETTE_HZ) % 7
        footer_changed = False
        if radar_page and self.crawl.visible:
            self.crawl = Crawl(self.footer.size)
        elif not radar_page and self.observations:
            footer_changed = self.crawl.advance(now, self.observations)
        rects = [rect for rect, dirty in ((self.clock, not radar_page and self.sec != sec),
                                          (self.footer, not radar_page and footer_changed),
                                          (self.live, self.phase != phase)) if rect and dirty]
        self.sec, self.phase = sec, phase
        self.band_r = None
        if not changed and rects:
            self.band_r = rects[0].unionall(rects[1:]).move(off).inflate(8, 8)
        return changed or bool(rects)

    def draw(self, s):
        page = self.pages[self.page]
        if self.cached is None:
            self.live = None
            self.table = None
            self.scroll_end = 0
            self.icons = []
            self.frames = []
            self.cached = self.frame.copy()
            self._heading(self.cached, page)
            if page in ("radar", "precip"):
                self._map(self.cached, page)
            elif page in ("local", "later"):
                self._forecast(self.cached, int(page == "later"))
            else:
                getattr(self, "_" + page)(self.cached)
        s.blit(self.cached, self.off)
        if self.table is not None:
            self._scroll(s)
        for kind, r in self.icons:
            s.blit(icon(kind, self.phase, r.size), r.move(self.off), special_flags=pygame.BLEND_PREMULTIPLIED)
        if self.frames:
            k = self.phase if page == "radar" else self.phase % (len(self.frames) + 4)
            image, label = self.frames[min(k, len(self.frames)-1)]
            m = self.map_rect.move(self.off)
            if image is None:
                text(s, "No Report Available", 30, m.centerx, m.centery, m.w, GOLD, "center")
            else:
                s.blit(image, m)
                s.blit(self.labels, m)
            if page == "radar":
                r = self.safe.move(self.off)
                text(s, label, 23, r.right-8, r.bottom-16, 150, WHITE, "right", 1)
                return
            r = self.body.move(self.off)
            text(s, label, 21, r.right, r.bottom-14, 125, GOLD, "right")
        clock = self.clock.move(self.off)
        dt = datetime.fromtimestamp(self.sec, self.zone)
        # The station clock has two wide, shallow lines with the same left and right edges.
        time_line = dt.strftime("%I:%M:%S %p").lstrip("0")
        date_line = dt.strftime("%a %b ").upper() + str(dt.day)
        for line, dy in ((time_line, -10), (date_line, 10)):
            text(s, line, 16, clock.x, clock.centery+dy, clock.w, WHITE, "left", 2.12)
        if self.observations:
            # Only static elements need horizontal burn-in protection.
            self.crawl.draw(s, self.footer.move(-W["orbit"], self.off[1]))

    def _none(self, s):
        if self.loading:
            msg = "Please Stand By"
        elif self.opts.get("place") == "custom" and not self.opts.get("where"):
            msg = "Location Not Set"
        else:
            msg = "No Report Available"
        self._message(s, msg)

    def _message(self, s, msg="No Report Available"):
        text(s, msg, 30, self.body.centerx, self.body.centery, self.body.w, GOLD, "center")

    def _measurements(self, c, station):
        def fmt(key, suffix):
            return "--" if c.get(key) is None else "%d%s" % (round(c[key]), suffix)
        f = self.units == "f"
        # A trend belongs to the same station report as its sea-level pressure.
        p = station.get("pressure")
        self.trend = None
        if isinstance(p, (int, float)) and 800 <= p <= 1100:
            trend = station.get("trend")
            if isinstance(trend, (int, float)) and math.isfinite(trend):
                self.trend = trend
        else:
            p = (self.reply.get("current") or {}).get("pressure_msl")
            unit = (self.reply.get("current_units") or {}).get("pressure_msl", "hPa")
            if unit != "hPa" or p is None or not 800 <= p <= 1100:
                p = None
        pressure = "--" if p is None else (f"{p/weather.HPA_PER_INHG:.2f}" if f else f"{round(p)} mb")
        visibility = c.get("visibility")
        unit = c.get("visibility_unit", (self.reply.get("current_units") or {}).get("visibility", "m"))
        if visibility is None or visibility < 0 or unit not in ("m", "ft"):
            extra = ("Feels Like", fmt("apparent_temperature", "°"))
        else:
            meters = visibility * .3048 if unit == "ft" else visibility
            distance = meters / (1609.344 if f else 1000)
            value = "%.1f" % distance if distance < 10 else str(round(distance))
            if c.get("visibility_plus"):
                value += "+"
            extra = ("Visibility", value + (" mi" if f else " km"))
        humidity = c.get("relative_humidity_2m")
        rh = fmt("relative_humidity_2m", "%") if humidity is not None and 0 <= humidity <= 100 else "--"
        rows = [("Humidity", rh), ("Dewpoint", fmt("dew_point_2m", "°"))]
        ceiling = station.get("ceiling")
        if ceiling is not None and ceiling >= 0:
            rows.append(("Ceiling", f"{ceiling} ft" if f else f"{round(ceiling*.3048)} m"))
        elif station.get("unlimited"):
            rows.append(("Ceiling", "Unlimited"))
        rows.extend((extra, ("Pressure", pressure)))
        gusts, wind = c.get("wind_gusts_10m"), c.get("wind_speed_10m")
        if gusts is not None and wind is not None and wind >= 1 and round(gusts) > round(wind):
            rows.append(("Gusts", fmt("wind_gusts_10m", " mph" if f else " km/h")))
        return rows

    def _observations(self):
        self.name = (self.place or {}).get("name") or "Local Area"
        now = time.time()
        self.report_date = datetime.fromtimestamp(now, self.zone).date()
        station = next((r for r in self.reply.get("stations", []) if 0 <= now-r["time"] < 7200
                        and r["name"].casefold() == self.name.casefold()
                        and math.hypot(r["lat"]-self.place["lat"], r["lon"]-self.place["lon"]) < .25), {})
        self.station_expires = station["time"] + 7200 if station else None
        model = self.reply.get("current") or {}
        day = model.get("is_day", 1)
        c = station.get("current") or model
        scale = self.units.upper()
        self.temp = "--" if c.get("temperature_2m") is None else f"{round(c['temperature_2m'])}°{scale}"
        sky = station.get("sky")
        if station.get("current") and sky in weatherdata.SYMBOLS:
            self.sky, self.kind = sky, weatherdata.SYMBOLS[sky]
            if sky == "Clear":
                self.sky, self.kind = weather.sky(0, day)
            elif not day and self.kind == "partly":
                self.kind = "partly_night"
        elif model.get("weather_code") in weather.WMO:
            self.sky, self.kind = weather.sky(model["weather_code"], day)
        else:
            self.sky, self.kind = "No Report", None
        self.wind = weather.wind_text(c.get("wind_direction_10m"), c.get("wind_speed_10m"), self.units)
        self.rows = self._measurements(c, station)
        readings = {key: value for key, value in self.rows if value != "--"}

        lines = self._current_lines(c, readings)
        lines.extend(self._records())
        if self.periods:
            lines.extend(f"Forecast for {title}: {forecast}" for title, forecast in self.periods[0])
        return lines

    def _current_lines(self, c, readings):
        """Keep the December 1993 reading order even when a field is missing."""
        scale = self.units.upper()
        lines = ["Conditions at " + self.name]
        if self.kind:
            lines.append(self.sky)
        if self.temp != "--":
            temperature = "Temp: " + self.temp
            index = weather.temperature_index(c, self.units)
            if index:
                temperature += f"    {index[0]}: {index[1]}°{scale}"
            lines.append(temperature)
        moisture = []
        if "Humidity" in readings:
            moisture.append("Humidity: " + readings["Humidity"])
        if "Dewpoint" in readings:
            moisture.append("Dewpoint: " + readings["Dewpoint"] + scale)
        if moisture:
            lines.append("   ".join(moisture))
        if "Pressure" in readings:
            pressure = "Barometric Pressure: " + readings["Pressure"]
            if self.trend is not None:
                pressure += " R" if self.trend > 0 else " F" if self.trend < 0 else " S"
            lines.append(pressure)
        if self.wind != "--":
            wind = "Wind: " + self.wind.replace(" mph", " MPH")
            if "Gusts" in readings:
                wind += "   Gusts to " + readings["Gusts"].split()[0]
            lines.append(wind)
        detail = []
        if "Visibility" in readings:
            distance = readings["Visibility"].replace(".0 ", " ")
            detail.append("Visib: " + distance + ("." if self.units == "f" else ""))
        if readings.get("Ceiling") == "Unlimited":
            detail.append("Ceiling Unlimited")
        elif "Ceiling" in readings:
            detail.append("Ceiling: " + readings["Ceiling"] + ("." if self.units == "f" else ""))
        if detail:
            lines.append("  ".join(detail))
        return lines

    def _records(self):
        today = self.report_date
        climate = self.reply.get("climate") or {}
        if climate.get("date") != str(today):
            return []
        lines = []
        amount = climate.get("precipitation")
        if amount is not None:
            if amount == "T":
                total = "Trace"
            else:
                total = f"{amount} in" if self.units == "f" else f"{float(amount)*25.4:.1f} mm"
            lines.append(f"{today:%B} Precipitation: {total}")
        def temp(value):
            return f"{value}°F" if self.units == "f" else f"{round((value-32)*5/9)}°C"

        high, low = climate.get("high"), climate.get("low")
        if high and low:
            lines.append(f"Normal High: {temp(high[2])}    Low: {temp(low[2])}")
        if high:
            lines.append(f"Record High: {temp(high[0])} in {high[1]}")
        if low:
            lines.append(f"Record Low: {temp(low[0])} in {low[1]}")
        return lines

    def _symbol(self, kind, cx, cy, height):
        if not kind:
            return
        r = pygame.Rect(0, 0, round(height * 72 / 52), height)
        r.center = cx, cy
        r.y = draw.even(r.y)
        self.icons.append((kind, r))
        if kind in ANIMATED:
            self.live = self.live.union(r) if self.live else r

    def _current(self, s):
        # The city and the five readings share a fixed baseline grid. Wind sits on
        # the last baseline, even when the station omits a measurement.
        r = self.panel
        pitch = min(W["row_pitch"], draw.even((r.h-44)/5))
        top = r.y + 20
        wind_y = top + pitch*5
        left = r.x + 30
        city_x = r.centerx - 4
        width = city_x - W["column_gap"] - left
        cx = left + width//2
        temp_x = self.title.x
        temp = self.temp.removesuffix(self.units.upper())
        text(s, temp, 44, temp_x, top+6, city_x-temp_x-12, WHITE, "left", .80)
        sky = "T'Storm" if self.sky == "Thunderstorm" else self.sky
        text(s, sky, 28, cx-8, top+pitch+4, width, WHITE, "center", 1.15, fit=True)
        icon_top = top+pitch+22
        icon_h = min(108, wind_y-24-icon_top)
        self._symbol(self.kind, cx, icon_top+icon_h//2, icon_h)
        gap = W["column_gap"]
        wind_width = min(84, width*2//5)
        text(s, "Wind:", 28, left, wind_y, wind_width, WHITE, "left", 1.16, fit=True)
        direction, _, speed = self.wind.removesuffix(" mph").partition(" ")
        if speed and self.units == "f":
            speed_width = min(width//4, measure(speed, 28)+4)
            compass_width = width - wind_width - speed_width - 2*gap
            text(s, direction, 28, left+wind_width+gap+min(compass_width, 56)//2,
                 wind_y, compass_width, WHITE, "center", fit=True)
            text(s, speed, 28, left+width, wind_y, speed_width, WHITE, "right", fit=True)
        else:
            text(s, self.wind, 28, left+width, wind_y, width-wind_width-gap, WHITE, "right", fit=True)

        right = r.right - 22
        text(s, self.name, 28, city_x, top, right-city_x, GOLD, "left", 1.10)
        tx = city_x + 22
        # Ceiling and gusts share the third row. The observation line carries both.
        readings = dict(self.rows)
        labels = ("Humidity", "Dewpoint", "Ceiling" if "Ceiling" in readings else "Gusts",
                  "Visibility" if "Visibility" in readings else "Feels Like", "Pressure")
        for i, label in enumerate(labels, 1):
            if label not in readings:
                continue
            value = readings[label]
            y = top + pitch*i
            edge = right
            if label == "Pressure" and self.trend:
                value = value.split()[0]
                text(s, "↑" if self.trend > 0 else "↓", 25, right, y, 18, GOLD, "right")
                edge -= 18
            if label == "Visibility":
                value = value.replace(".0 ", " ")
            room = edge - tx - gap
            label_width = measure(label, 28, 1.06) + 4
            value_width = measure(value, 28) + 4
            if label_width + value_width > room:
                label_width = round(room * label_width / (label_width + value_width))
            text(s, label, 28, tx, y, label_width, WHITE, "left", 1.06, fit=True)
            text(s, value, 28, edge, y, room-label_width, WHITE, "right", fit=True)

    def _heading(self, s, page):
        titles = TITLES[page]
        if page == "extended":
            place = self.place or {}
            region = place.get("region") or self.name
            if abs(place.get("lat", 0)-30.27) < .85 and abs(place.get("lon", 0)+97.74) < 1.1:
                region = "Central Texas"
            elif abs(place.get("lat", 0)-37.21) < .7 and abs(place.get("lon", 0)+93.29) < 1:
                region = "The Ozarks"
            titles = (region, *titles)
        if page == "travel":
            titles = (*titles, "For " + self.forecast_day)
        elif page == "outlook":
            titles = (*titles, self.forecast_day)
        if page == "radar":
            return
        r = self.title
        for i, title in enumerate(titles):
            cy = r.centery - 4 + (0 if len(titles) == 1 else 26*i-13)
            region = i == 0 and page == "extended"
            text(s, title, 27, r.x, cy, r.w, WHITE if region else GOLD, "left", 1.25, fit=not region)

    def _stations(self):
        return [r for r in self.reply.get("stations", []) if self.sec-r["time"] < 7200]

    def _latest(self, s):
        count = W["station_rows"]
        rows = weatherdata.nearby(self._stations(), self.name, count + W["station_extra"])
        if not rows:
            return self._message(s)
        r = self.panel.inflate(-40, -20)
        pitch = draw.even((r.h-24)/count)
        self.view = pygame.Rect(r.x, r.y+24, r.w, pitch*count)
        edges = [round(r.w*f) for f in (0, .41, .54, .816, 1)]
        gap = W["column_gap"]
        for j, label in enumerate(("°"+self.units.upper(), "Weather", "Wind"), 1):
            x = edges[j+1]-gap if j == 1 else edges[j]
            text(s, label, 20, r.x+x, r.y+8, edges[j+1]-edges[j]-gap,
                 WHITE, "right" if j == 1 else "left", 1.38, fit=True)
        self.table = pygame.Surface((r.w, pitch*len(rows)), pygame.SRCALPHA)
        size = min(29, pitch-6)
        unit = " mph" if self.units == "f" else " km/h"
        for i, (name, temp, sky, wind) in enumerate(rows):
            y = i*pitch + pitch//2 - 2
            if measure(name, size) > edges[1]:
                name = name.split("-", 1)[0]
            text(self.table, name, size, 0, y, edges[1]-4)
            text(self.table, str(temp), size, edges[2]-gap, y, edges[2]-edges[1]-gap, WHITE, "right", fit=True)
            text(self.table, sky, size, edges[2], y, edges[3]-edges[2]-gap, fit=True)
            direction, _, speed = wind.removesuffix(unit).partition(" ")
            width = r.w-edges[3]
            speed_width = min(width//2, measure(speed, size)+4) if speed else 0
            text(self.table, direction, size, edges[3], y, width-speed_width-4, fit=True)
            text(self.table, speed, size, r.w, y, speed_width, WHITE, "right", fit=True)
        self._scroll_time((len(rows)-count)*ROW_S)

    def _travel(self, s):
        rows = self.outlook["travel"]
        r = self.panel
        # A dark horizon behind the scroll stays fixed as the gold rows pass over it.
        sky = W["travel_sky"]
        top = self.logo.bottom+6
        half = draw.even((r.bottom-top)/2)
        s.fill(sky[1], (0, r.y, s.get_width(), r.h))
        gradient(s, pygame.Rect(0, top, s.get_width(), half), sky)
        gradient(s, pygame.Rect(0, top+half, s.get_width(), r.bottom-top-half), sky[::-1])
        station(s, self.logo)
        pitch = draw.even((r.bottom-top)/W["travel_rows"])
        self.view = pygame.Rect(r.x, top, r.w, pitch*W["travel_rows"])
        self.table = pygame.Surface((r.w, pitch*len(rows)), pygame.SRCALPHA)
        columns = [round(r.w*v) for v in (.81, .93)]
        for label, x in zip(("LOW", "HIGH"), columns):
            text(s, label, 16, r.x+x, r.y+12, r.w//9, GOLD, "center", 1.52, fit=True)
        size = min(44, pitch-14)
        height = min(W["travel_symbol"], pitch-8)
        for j, (city, _, _, kind, low, high) in enumerate(rows):
            y = j*pitch+pitch//2
            text(self.table, city, size, 24, y-2, round(r.w*.48), GOLD, "left", .88, fit=True)
            symbol = icon("fog_map" if kind == "fog" else kind, 0, (round(height*1.32), height))
            box = symbol.get_rect(center=(round(r.w*.60), y))
            box.y = draw.even(box.y)
            self.table.blit(symbol, box, special_flags=pygame.BLEND_PREMULTIPLIED)
            for value, x in zip((low, high), columns):
                text(self.table, str(value), size, x, y-2, r.w//9, GOLD, "center", .79, fit=True)
        self._scroll_time(TRAVEL_S-6)

    def _scroll_time(self, seconds):
        self.scroll_distance = self.table.get_height()-self.view.h
        if self.scroll_distance > 0:
            self.live = self.view
            self.scroll_end = round(seconds*SCROLL_FPS)
            self.blend = pygame.Surface(self.view.size)
            self.edges = pygame.Surface((self.view.w, 2))

    def _scroll(self, s):
        """Blend adjacent even-row positions. Keep the headings and panel fixed."""
        view = self.view
        target = view.move(self.off)
        offset = min(self.phase, self.scroll_end)*self.scroll_distance/max(1, self.scroll_end)
        y = draw.even(offset)
        s.blit(self.table, target, (0, y, *view.size))
        if offset > y:
            self.blend.blit(self.cached, (0, 0), view)
            self.blend.blit(self.table, (0, 0), (0, y+2, *view.size))
            self.blend.set_alpha(round((offset-y)*127.5))
            s.blit(self.blend, target)
        if 0 < offset < self.table.get_height()-view.h:
            # Feather only the entry and exit edges of the moving list.
            for dy, alpha in ((0, 178), (2, 96), (4, 32)):
                self.edges.set_alpha(alpha)
                for top in (view.y+dy, view.bottom-2-dy):
                    self.edges.blit(self.cached, (0, 0), (view.x, top, view.w, 2))
                    s.blit(self.edges, (target.x, top+self.off[1]))

    def _region_map(self, s):
        rect = pygame.Rect(0, self.panel.y, s.get_width(), self.panel.h)
        area = weathermap.Area(self.place, rect.size, regional=True)
        base, cities, _ = area.atlas(W["regional"])
        s.blit(base, rect)
        station(s, self.logo)
        return rect, area, cities

    def _outlook(self, s):
        rect, area, _ = self._region_map(s)
        candidates = [(self.name, self.place["lat"], self.place["lon"], *self.local_high)]
        candidates.extend((name, lat, lon, str(high), kind)
                          for name, lat, lon, kind, _, high in self.outlook["region"])
        self._plot(s, area, rect, candidates, True)

    def _regional(self, s):
        rect, area, cities = self._region_map(s)
        day = self.reply.get("current", {}).get("is_day", 1)
        reports = self._stations()
        candidates = [(self.name, self.place["lat"], self.place["lon"], self.temp.split("°")[0], self.kind)]

        def priority(city):
            pop, _, lat, lon = city
            x, y = area.pixel(lat, lon)
            # Favor nearby cities, then major population centers.
            distance = math.hypot(x-rect.centerx, y-rect.h//2)
            return distance - 70 * math.log10(max(1, pop))

        # Match named cities to nearby airports so a suburb cannot displace its parent city.
        for _, name, lat, lon in sorted(cities[:100], key=priority):
            name = name.replace("Saint ", "St ").replace("St. ", "St ")
            if name.casefold() == self.name.casefold():
                continue
            matches = [r for r in reports if r["name"].casefold().startswith(name.casefold())
                       and math.hypot(r["lat"]-lat, r["lon"]-lon) < .45]
            if matches:
                match = min(matches, key=lambda r: math.hypot(r["lat"]-lat, r["lon"]-lon))
                candidates.append((name, lat, lon, str(match["temp"]), weatherdata.SYMBOLS.get(match["sky"])))
        candidates.extend((r["name"], r["lat"], r["lon"], str(r["temp"]), weatherdata.SYMBOLS.get(r["sky"]))
                          for r in reports)
        self._plot(s, area, rect, candidates, day)

    def _plot(self, s, area, rect, candidates, day):
        """Place each temperature and symbol close to the city's map position."""
        occupied = [self.logo.inflate(10, 10)]
        used = set()
        bounds = self.panel.inflate(-8, -8)
        for name, lat, lon, temp, kind in candidates:
            if not kind or name in used:
                continue
            px, py = area.pixel(lat, lon)
            py += rect.y
            if not bounds.collidepoint(px, py):
                continue
            if used and math.hypot(px-rect.centerx, py-rect.centery) < 52:
                continue
            if not day:
                kind = {"sunny": "clear", "partly": "partly_night"}.get(kind, kind)
            width = max(86, min(158, measure(name, 25)+6))
            box = pygame.Rect(0, 0, width, 62)
            # Offset by less than one symbol. Skip crowded locations before moving a
            # reading across a state line or into a different metropolitan area.
            for dx, dy in ((0, 0), (0, -4), (0, 4), (0, -10), (0, 10),
                           (-16, 0), (16, 0), (0, -18), (0, 18), (-32, 0), (32, 0),
                           (-24, -18), (24, -18), (-24, 18), (24, 18)):
                box.center = px+dx, draw.even(py+dy)
                box.clamp_ip(bounds)
                if (abs(box.centerx-px) <= 32 and abs(box.centery-py) <= 22
                        and box.collidelist(occupied) < 0):
                    break
            else:
                continue
            used.add(name)
            occupied.append(box.inflate(8, 2))
            text(s, name, 25, box.centerx, box.y+10, width, WHITE, "center")
            text(s, temp, 39, box.centerx-2, box.y+44, 44, GOLD, "right", .79)
            self._symbol("fog_map" if kind == "fog" else kind, box.centerx+20, box.y+44, 36)
            if len(used) == 8:
                break

    def _forecast(self, s, index):
        if len(self.periods) <= index or not self.periods[index]:
            return self._message(s)
        r = self.body.inflate(-12, -16)
        for size in range(30, 13, -1):
            paragraphs = []
            for title, line in self.periods[index]:
                lines = []
                words = []
                for word in (title+"..."+line).upper().split():
                    # Keep a measurement with its unit across a line break.
                    if words and word in ("MPH.", "KM/H.", "PERCENT."):
                        words[-1] += " " + word
                    else:
                        words.append(word)
                for word in words:
                    if lines and measure(lines[-1]+" "+word, size, .96) <= r.w-6:
                        lines[-1] += " "+word
                    else:
                        lines.append(word)
                paragraphs.append(lines)
            pitch = draw.even(size + 9)
            count = sum(map(len, paragraphs))
            gap = 12 if len(paragraphs) > 1 else 0
            if count*pitch+gap <= r.h:
                break
        pitch = min(pitch, draw.even((r.h-gap)/count))
        y = r.top + pitch//2
        for lines in paragraphs:
            for line in lines:
                text(s, line, size, r.x, y, r.w, WHITE, "left", .96)
                y += pitch
            y += gap

    def _extended(self, s):
        if not self.days:
            return self._message(s)
        r = self.panel
        gradient(s, r, W["sides"])
        n = len(self.days)
        gap = 16
        w = min((r.w-gap*(n-1))//n, 168)
        left = r.centerx-(w*n+gap*(n-1))//2
        for i, (day, sky, kind, hi, lo) in enumerate(self.days):
            cell = pygame.Rect(left+(w+gap)*i, r.y+8, w, r.h-12)
            card(s, cell)
            cx, h, y = cell.centerx, cell.h, cell.y
            text(s, day, 28 if h > 236 else 24, cx, y+32, w-16, WHITE, "center")
            # Leave space between the day and the symbol at the largest screen margins.
            top = y + 50
            bottom = y + draw.even(h*.48)
            self._symbol(kind, cx, (top+bottom)//2, min(92, bottom-top))
            lines = ("T'Storms" if sky == "Thunderstorm" else sky).split(" ", 1)
            for j, line in enumerate(lines):
                text(s, line, 28 if h > 236 else 22, cx, y+h*(.54+.12*j), w-14, WHITE, "center")
            for label, value, dx in (("Lo", lo, -w//4), ("Hi", hi, w//4)):
                text(s, label, 25 if h > 236 else 20, cx+dx, y+h*.77, w//2-8, WHITE, "center")
                text(s, str(value), 46 if h > 236 else 36, cx+dx, y+h*.895,
                     w//2-9, WHITE, "center", .74)
        station(s, self.logo)

    def _almanac(self, s):
        r = self.panel
        daily = self.reply.get("daily") or {}
        today = datetime.fromtimestamp(self.sec, self.zone).date()
        dates = daily.get("time") or []
        first = dates.index(str(today)) if str(today) in dates else 0
        # The two sun columns and four moon columns have independent grids.
        top = draw.even(r.h*.32)
        split = r.y+top
        gradient(s, pygame.Rect(0, r.y, s.get_width(), top), W["sunrise"])
        gradient(s, pygame.Rect(0, split, s.get_width(), r.bottom-split), W["moon_sky"])
        station(s, self.logo)
        size = min(27, top//3-4)
        for row, label in enumerate(("", "Sunrise:", "Sunset:")):
            y = r.y+(row+.46)*(top-4)/3
            text(s, label, size, r.x+round(r.w*.27), y, r.w//4, WHITE, "right", 1.16, fit=True)
            for j in range(2):
                i = first+j
                if i >= len(dates):
                    continue
                value = date.fromisoformat(dates[i]).strftime("%A")
                if row:
                    entries = daily.get(label[:-1].lower()) or []
                    value = lineup.fmt_hm_12(datetime.fromisoformat(entries[i])).lower() \
                        if i < len(entries) and entries[i] else "--"
                text(s, value, size, r.x+r.w*(.50+.33*j), y, r.w//3-10,
                     WHITE if row else GOLD, "center", 1.15, fit=True)

        events = [(phase, date.fromisoformat(d)) for phase, d in self.reply.get("phases", [])
                  if d >= str(today)]
        height = r.bottom-split
        if not events:
            text(s, "Moon Data Unavailable", 24, r.centerx, split+height//2, r.w, WHITE, "center")
            return
        size = min(28, height//7)
        text(s, "Moon Data:", size, r.x+16, split+height*.09, r.w-32, GOLD, "left", 1.16)
        diameter = draw.even(min(W["moon_size"], height*.46))
        y = draw.even(split+height*.56-diameter/2)
        for j, (phase, d) in enumerate(events[:4]):
            cx = r.x+round(r.w*(j+.5)/4)
            text(s, phase, size, cx, split+height*.25, r.w//4-8, WHITE, "center", 1.14)
            disc = lunar(phase, self.place["lat"] < 0)
            s.blit(pygame.transform.smoothscale(disc, (diameter, diameter)),
                   (cx-diameter//2, y), special_flags=pygame.BLEND_PREMULTIPLIED)
            text(s, f"{d:%b} {d.day}", size, cx, split+height*.875, r.w//4-8, WHITE, "center", 1.14, fit=True)

    def _map(self, s, page):
        r = self.body
        if page == "radar":
            self._radar_header(s)
            y = self.logo.bottom+4
            self.live = self.map_rect = pygame.Rect(0, y, s.get_width(), s.get_height()-y)
            area = weathermap.Area(self.place, self.map_rect.size)
            base, cities, roads = area.atlas(W["map"])
            self.labels = self._labels(area, cities, roads)
            size = weathermap.SIZE
            frames = [(weathermap.levels(data), lineup.fmt_hm_12(datetime.fromtimestamp(stamp, self.zone)))
                      for stamp, data in self.reply["radar"]["frames"]]
        else:
            g = self.grid or {}
            if not g.get("hours") or not any(c for row in g.get("cells", []) for c in row):
                return self._message(s)
            size = (56, 28)
            levels = weather.grid_frames(g, self.units, *size)
            if all(frame is None for frame in levels):
                return self._message(s)
            # Forecast cells have a different projection from radar.
            self.live = r
            self.map_rect = pygame.Rect(r.x, r.y+8, r.w, r.h-40)
            base = pygame.Surface(self.map_rect.size)
            base.fill(W["map"][1])
            frames = zip(levels, g["hours"])
            self.labels = pygame.Surface(self.map_rect.size, pygame.SRCALPHA)
            x, y = self.labels.get_rect().center
            pygame.draw.circle(self.labels, WHITE, (x, y), 4)
            text(self.labels, self.name, 22, x+8, y, x-12)
            self._legend(s, r.x, r.bottom-16, 300)
        for raw, label in frames:
            if raw is None:
                self.frames.append((None, label))
                continue
            pixels = pygame.image.frombytes(raw, size, "P")
            pixels.set_palette([(0, 0, 0)] + W["radar"] + [W["map"][3]])
            pixels.set_colorkey(0)
            image = base.copy()
            image.blit(pygame.transform.scale(pixels, self.map_rect.size), (0, 0))
            self.frames.append((image, label))

    def _radar_header(self, s):
        r = self.header
        s.fill(W["sky"][0])
        gradient(s, pygame.Rect(0, r.y-6, s.get_width()-46, self.logo.h+10), W["radar_header"], 74)
        station(s, self.logo)
        x = self.title.x
        width = min(260, r.right-x-126)
        for j, word in enumerate(("Local", "Radar")):
            text(s, word, 38, x, r.y+18+36*j, r.right-width-x-12, WHITE, "left", 1.12)
        cx = r.right-width//2
        text(s, "PRECIP", 22, cx, r.y+12, width, GOLD, "center")
        self._legend(s, r.right-width, r.y+38, width)
        span = "Past Hour" if len(self.reply["radar"]["frames"]) >= 6 else "Incomplete Data"
        text(s, span, 20, cx, r.y+64, width, GOLD, "center")

    def _legend(self, s, x, y, width):
        text(s, "Light", 21, x, y, 58, GOLD)
        step = (width-126)//len(W["radar"])
        for i, color in enumerate(W["radar"]):
            s.fill(color, (x+58+i*step, draw.even(y-10), step, 20))
        text(s, "Heavy", 21, x+width, y, 64, GOLD, "right")

    def _labels(self, area, cities, roads):
        layer = pygame.Surface(self.map_rect.size, pygame.SRCALPHA)
        bounds = self.safe.clip(self.map_rect).move(0, -self.map_rect.top).inflate(-10, -8)
        occupied = [pygame.Rect(bounds.right-150, bounds.bottom-38, 150, 38)]
        reports = self._stations()
        names = [(r["code"][1:], r["lat"], r["lon"]) for r in reports
                 if len(r["code"]) == 4 and r["code"].startswith("K") and r["code"][1:].isalpha()]
        if not names:
            names = [(self.name, self.place["lat"], self.place["lon"])]
            names.extend((name, lat, lon) for _, name, lat, lon in cities)
        for name, lat, lon in names:
            px, py = area.pixel(lat, lon)
            width = min(148, measure(name, 24, 1)+6)
            box = pygame.Rect(0, 0, width, 30)
            box.center = px, draw.even(py)
            if not bounds.collidepoint(px, py):
                continue
            box.clamp_ip(bounds)
            if box.collidelist(occupied) >= 0:
                continue
            occupied.append(box.inflate(26, 24))
            text(layer, name, 24, box.centerx, box.centery, width, WHITE, "center", 1)
            if len(occupied) >= 10:
                break
        marked = set()
        for route, x, y in sorted(roads, key=lambda p: abs(p[2]-bounds.centery)):
            box = pygame.Rect(x-16, draw.even(y-14), 32, 28)
            if route in marked or not bounds.contains(box) or box.collidelist(occupied) >= 0:
                continue
            occupied.append(box.inflate(32, 32))
            marked.add(route)
            shield(layer, box, route)
            if len(marked) == 3:
                break
        return layer
