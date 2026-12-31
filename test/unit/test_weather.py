"""Weather reports, radar tiles and partial redraws. No network requests."""
import os
import time
import unittest
from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame  # noqa: E402

from batoplex import weather, weatherdata, weathermap  # noqa: E402
from batoplex.savers.weather import Saver  # noqa: E402

AUSTIN = {"name": "Austin", "lat": 30.27, "lon": -97.74, "country": "US"}


def forecast():
    start = datetime(2026, 12, 30, 18)
    hours = [start + timedelta(hours=i) for i in range(40)]
    return {"current": {"time": start.isoformat(), "temperature_2m": 65, "weather_code": 95},
            "hourly": {"time": [h.isoformat() for h in hours],
                       "is_day": [int(6 <= h.hour < 18) for h in hours],
                       "weather_code": [0]*12 + [61]*28,
                       "temperature_2m": [45]*12 + [70]*12 + [52]*12 + [-100]*4,
                       "wind_speed_10m": [5, 10]*20, "wind_direction_10m": [315]*40,
                       "precipitation_probability": [0]*12 + [60]*28},
            "daily": {"time": ["2026-12-30", "2026-12-31", "2027-01-01", "2027-01-02"],
                      "temperature_2m_max": [55]*4, "temperature_2m_min": [30]*4,
                      "weather_code": [0, 56, 95, 0]}}


class Weather(unittest.TestCase):
    def test_next_36_hours_local_time(self):
        first, second = weather.forecast_pages(forecast(), "f")
        self.assertEqual([t for t, _ in first + second], ["Tonight", "Thursday", "Thursday Night"])
        self.assertIn("Clear. Lows in the mid 40s.", first[0][1])
        self.assertIn("Northwest winds 5 to 10 mph", first[0][1])
        self.assertIn("Chance of precipitation 60 percent", first[1][1])
        self.assertIn("Highs in the lower 70s", first[1][1])
        self.assertIn("Lows in the lower 50s", second[0][1])

    def test_current_conditions_spacing(self):
        from batoplex.savers import weather as display
        from batoplex.savers.weatherfont import text

        for margin, units in ((None, "f"), (72, "c")):
            area = pygame.Rect(40, 36, 560, 408) if not margin else pygame.Rect(72, 72, 496, 336)
            host = SimpleNamespace(area=area, inset=True, app=None)
            with self.subTest(units=units), patch.object(weather, "load_cache", return_value={}):
                saver = Saver(host, {})
                report = forecast()
                report["current"].update(visibility=9656, wind_speed_10m=103, wind_gusts_10m=115,
                                         relative_humidity_2m=100, dew_point_2m=57,
                                         temperature_2m=-104, weather_code=56, wind_direction_10m=315)
                report["stations"] = [dict(AUSTIN, time=time.time(), pressure=1006, trend=1, ceiling=7500)]
                saver._accept(AUSTIN, units, report, None, time.time())
                saver.update(0, 0)
                self.assertEqual(saver.title.left-saver.logo.right, 20)
                self.assertGreaterEqual(saver.clock.left-saver.title.right, 12)
                if not margin:
                    self.assertEqual(saver.title.move(saver.off).left, 166)
                    self.assertEqual(saver.clock.move(saver.off).left, 402)
                    self.assertEqual(saver.panel.move(saver.off), pygame.Rect(54, 94, 522, 308))

                boxes = {"logo": saver.logo.inflate(8, 8)}

                def check(surface, value, *args, **opts):
                    layer = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
                    text(layer, value, *args, **opts)
                    boxes[value] = layer.get_bounding_rect()

                saver.icons = []
                with patch.object(display, "text", side_effect=check):
                    saver._heading(saver.frame, "current")
                    saver._current(saver.frame)
                boxes["symbol"] = saver.icons[0][1]
                self.assertEqual(boxes["Pressure"].top, boxes["Wind:"].top)
                if not margin:
                    self.assertEqual(boxes["Pressure"].top-boxes["Humidity"].top, 4*42)
                for name, box in boxes.items():
                    for other, rect in boxes.items():
                        if name != other:
                            self.assertFalse(rect.colliderect(box), (name, other, box, rect))

    def test_changes_near_daybreak(self):
        reply = forecast()
        reply["hourly"]["weather_code"][10:12] = [45, 45]
        first, _ = weather.forecast_pages(reply, "f")
        self.assertIn("Areas of fog developing toward daybreak.", first[0][1])

    def test_austin_and_springfield_maps(self):
        springfield = dict(AUSTIN, name="Springfield", lat=37.22, lon=-93.30, region="Missouri")
        host = SimpleNamespace(area=pygame.Rect(40, 36, 560, 408), inset=True, app=None)
        for place, region, code, route in ((AUSTIN, "Central Texas", "AUS", 35),
                                           (springfield, "The Ozarks", "SGF", 44)):
            with self.subTest(city=place["name"]), patch.object(weather, "load_cache", return_value={}):
                saver = Saver(host, {})
                row = dict(place, code="K"+code, time=time.time(), pressure=1020.2,
                           trend=-1.2, ceiling=2500, temp=45, sky="Cloudy", wind="SE 10 mph")
                saver._accept(place, "f", dict(forecast(), stations=[row]), None, time.time())
                self.assertIn(("Ceiling", "2500 ft"), saver.rows)
                self.assertEqual(saver.trend, -1.2)
                screen = saver.frame.copy()
                saver.map_rect = pygame.Rect(0, 120, 648, 368)
                area = weathermap.Area(place, saver.map_rect.size)
                _, cities, roads = area.atlas([(0, 0, 0)] * 6)
                self.assertIn(route, [number for number, _, _ in roads])
                with patch("batoplex.savers.weather.text") as draw_text:
                    saver._heading(screen, "extended")
                    saver._labels(area, cities, roads)
                    labels = [call.args[1] for call in draw_text.call_args_list]
                    self.assertIn(region, labels)
                    self.assertIn(code, labels)

    def test_rain_palette_and_stationary_symbols(self):
        from batoplex.savers.weatherart import icon

        for kind in ("rain", "drizzle", "storm", "heavy", "showers"):
            frames = [icon(kind, i) for i in range(7)]
            self.assertEqual(len({pygame.image.tobytes(f, "RGB") for f in frames}), 7)
            self.assertEqual(len({pygame.image.tobytes(f.subsurface((0, 0, 144, 58)), "RGB")
                                  for f in frames}), 1)
            self.assertEqual(len({pygame.image.tobytes(f, "RGBA")[3::4] for f in frames}), 1)
            self.assertIs(icon(kind, 7), frames[0])
        for kind in ("fog", "fog_map", "clear", "snow", "cloudy"):
            self.assertIs(icon(kind, 0), icon(kind, 4))
        for i in range(7):
            # Follow one color four rows down the diagonal, including the wrap.
            self.assertEqual(icon("rain", i).get_at((49, 79)), icon("rain", i+1).get_at((46, 83)))

    def test_fog_keeps_both_lights_and_the_gold_label(self):
        from batoplex.savers.weatherart import icon
        from batoplex.tokens import WEATHER

        # Wilmington, October 17, 1993. Current Conditions shows the label twice.
        # https://twcclassics.com/watch.php?file=whispers-of-light93
        for kind in ("fog", "fog_map"):
            with self.subTest(kind=kind):
                symbol = icon(kind, 0)
                lights = pygame.mask.from_threshold(symbol, WEATHER["fog"][2], (8, 8, 8, 255))
                boxes = sorted(lights.get_bounding_rects(), key=lambda r: r.x)
                self.assertEqual(len(boxes), 2)
                label = pygame.mask.from_threshold(symbol, WEATHER["yellow"], (8, 8, 8, 255))
                self.assertGreater(label.count(), 0)
                self.assertGreater(min(r.top for r in label.get_bounding_rects()), boxes[0].bottom)

    def test_crawl_preserves_text_across_refresh_and_wrap(self):
        from batoplex.savers.weather import Crawl
        from batoplex.tokens import WEATHER

        rect = pygame.Rect(0, 0, 552, WEATHER["footer"])
        crawl = Crawl(rect.size)
        layer = pygame.Surface(rect.size)

        def frame(field, lines):
            self.assertTrue(crawl.advance(field / 60, lines))
            layer.fill((0, 0, 0))
            crawl.draw(layer, rect)
            return layer.copy()

        def shifted(first, second, shift):
            offset = WEATHER["crawl_fade"]
            width = rect.w - 2*offset - shift
            a = first.subsurface((offset+shift, 0, width, rect.h))
            b = second.subsurface((offset, 0, width, rect.h))
            self.assertEqual(pygame.image.tobytes(a, "RGB"), pygame.image.tobytes(b, "RGB"))

        old = ["Fog", "North wind", "Visibility: 3 mi"]
        new = ["Rain", "West wind"]
        first = frame(0, old)
        self.assertFalse(crawl.advance(.001, old))
        second = frame(1, new)
        shifted(first, second, 1)
        previous = frame(10, new)
        shifted(second, previous, 9)
        for tick in range(11, 900, 5):
            current = frame(tick, new)
            shifted(previous, current, 1 if tick == 11 else 5)
            self.assertTrue(current.get_bounding_rect().w > 400)
            previous = current

    def test_city_forecasts_share_one_request(self):
        daily = dict(time=["2026-12-30", "2026-12-31"], weather_code=[None, 63],
                     temperature_2m_min=[21, 0], temperature_2m_max=[33, 7])
        reports = [dict(daily=daily)] * (len(weatherdata.TRAVEL)+1)
        with patch.object(weathermap.Area, "destinations", return_value=[("Waco", 31.55, -97.15)]), \
                patch.object(weather, "_get", return_value=reports) as fetch:
            data = weatherdata.outlook(AUSTIN, "c")
            fetch.assert_called_once()
            query = fetch.call_args.args[1]
            self.assertEqual(query["temperature_unit"], "celsius")
            self.assertEqual(len(query["latitude"].split(",")), len(reports))
            self.assertNotIn("2026-12-30", data)
            self.assertEqual(data["2026-12-31"]["region"], [("Waco", 31.55, -97.15, "rain", 0, 7)])
            fetch.return_value = reports[:-1]
            self.assertIsNone(weatherdata.outlook(AUSTIN, "f"))

    def test_travel_forecast_and_short_cycle(self):
        now = datetime(2026, 12, 30, 23, tzinfo=timezone.utc).timestamp()
        cities = dict(travel=[(*point, "cloudy", -12, 0) for point in weatherdata.TRAVEL],
                      region=[(*point, "rain", 33, 45) for point in weatherdata.TRAVEL[:5]])
        reply = dict(forecast(), timezone="America/Chicago", outlook_at=now, outlook={"2026-12-31": cities})
        host = SimpleNamespace(area=pygame.Rect(72, 72, 496, 336), app=None, inset=True)
        with patch.object(weather, "load_cache", return_value={}), patch("time.time", return_value=now):
            saver = Saver(host, {})
            saver._accept(AUSTIN, "f", reply, None, now)
            screen = pygame.Surface((641, 480))

            def render(t, expected):
                saver.update(t*1000, t)
                saver.draw(screen)
                self.assertEqual(saver.pages[saver.page], expected)
                return pygame.image.tobytes(screen.subsurface(saver.panel.move(saver.off)), "RGB")

            render(0, "current")
            first = render(105, "travel")
            self.assertEqual(saver.forecast_day, "Thursday")
            self.assertGreater(saver.view.top, saver.logo.bottom+4)
            self.assertEqual(first, render(108, "travel"))
            mid = render(125, "travel")
            self.assertNotEqual(first, mid)
            saver.reply.pop("outlook")
            saver._pages()
            self.assertEqual(mid, render(125, "travel"))
            last = render(147, "travel")
            self.assertNotEqual(mid, last)
            self.assertEqual(last, render(149, "travel"))
            render(150, "outlook")
            render(165, "precip")
            render(180, "current")
            self.assertNotIn("travel", saver.pages)
            render(285, "precip")
            render(300, "current")

    def test_station_order_and_scroll(self):
        now = time.time()
        host = SimpleNamespace(area=pygame.Rect(40, 36, 560, 408), app=None, inset=True)
        with patch.object(weather, "load_cache", return_value={}):
            saver = Saver(host, {})
        reports = [dict(name=city, sky="Cloudy", wind="NNW 10 mph", temp=i, time=now)
                   for i, city in enumerate("MmlkjihgfedcbaZ")]
        rows = weatherdata.nearby(reports, "Austin", 13)
        self.assertEqual([r[0] for r in rows], list("abcdefghijklM"))
        saver._accept(AUSTIN, "f", dict(forecast(), stations=reports), None, now)
        screen = pygame.Surface((641, 480))
        saver.update(0, 0)

        def table_at(seconds):
            saver.update(seconds*1000, seconds)
            saver.draw(screen)
            return pygame.image.tobytes(screen.subsurface(saver.view.move(saver.off)), "RGB")

        first = table_at(15)
        heading = saver.view.move(saver.off)
        heading.y -= 24
        heading.h = 24
        title = pygame.image.tobytes(screen.subsurface(heading), "RGB")
        self.assertEqual(first, table_at(19))
        mid = table_at(19.5)
        self.assertNotEqual(first, mid)
        self.assertTrue(saver.band().contains(saver.view.move(saver.off)))
        self.assertNotEqual(mid, table_at(19.55))
        self.assertEqual(pygame.image.tobytes(screen.subsurface(heading), "RGB"), title)
        last = table_at(28)
        self.assertEqual(saver.phase, saver.scroll_end)
        self.assertNotEqual(first, last)
        self.assertEqual(last, table_at(29.9))

        saver.reply["stations"] = reports[:6]
        saver.cached = None
        self.assertEqual(table_at(15), table_at(29.9))
        self.assertIsNone(saver.live)

    def test_almanac_layout_does_not_change_with_records(self):
        day = "2026-12-30"
        now = datetime(2026, 12, 30, 18, tzinfo=timezone.utc).timestamp()
        climate = dict(date=day, high=[86, 2024, 62], low=[19, 1983, 37])
        phases = [("Last", day), ("New", "2027-01-07"), ("First", "2027-01-15"), ("Full", "2027-01-22")]
        for margin in (36, 72):
            area = pygame.Rect(margin, margin, 640-2*margin, 480-2*margin)
            host = SimpleNamespace(area=area, app=None, inset=True)
            report = dict(forecast(), phases=phases, climate=climate, timezone="America/Chicago")
            report["daily"].update(sunrise=[day+"T07:25"]*2, sunset=[day+"T17:45"]*2)
            with patch.object(weather, "load_cache", return_value={}), patch("time.time", return_value=now):
                saver = Saver(host, {})
                saver._accept(AUSTIN, "c", report, None, now)
                saver.update(0, 0)
                screen = pygame.Surface((641, 480))
                body, lines = set(), set()
                for t in (90, 95, 100, 101):
                    if t == 101:
                        saver.reply.pop("climate")
                        saver._pages()
                    saver.update(t*1000, t)
                    saver.draw(screen)
                    body.add(pygame.image.tobytes(screen.subsurface(saver.panel.move(saver.off)), "RGB"))
                    lines.add(pygame.image.tobytes(screen.subsurface(saver.footer.move(saver.off)), "RGB"))
                    if t == 95:
                        self.assertIn("Record High: 30° in 2024", saver.observations)
                self.assertEqual(len(body), 1)
                self.assertEqual(len(lines), 4)

    def test_radar_timing_and_palette(self):
        from batoplex.savers.weather import radar_index
        from batoplex.tokens import WEATHER

        indices = [radar_index(6, .35*i+.01) for i in range(43)]
        self.assertEqual(indices, ([5]*4 + list(range(5)))*3 + [5]*16)
        self.assertEqual({radar_index(1, t) for t in range(15)}, {0})
        self.assertEqual(weathermap._level((255, 170, 255, 255)), 6)
        self.assertEqual(weathermap._level((0, 255, 0, 255)), 6)
        self.assertEqual(weathermap._level((0, 255, 0, 0)), 0)
        self.assertEqual(weather.NO_SAMPLE, len(WEATHER["radar"])+1)

    def test_station_reports(self):
        report = dict(name="Taylor Muni, TX, US", lat=30.57, lon=-97.44, temp=20, wspd=10,
                      wdir=90, wxString="-RA", obsTime=time.time())
        reports = [report, report, dict(report, name="Austin, TX, US"),
                   dict(report, name="Expired", obsTime=time.time()-8000)]
        with patch.object(weather, "_get", return_value=reports):
            self.assertEqual(weatherdata.nearby(weatherdata.stations(AUSTIN, "f"), AUSTIN["name"]),
                             [("Taylor", 68, "Rain", "E 12 mph")])
            self.assertEqual(weatherdata.nearby(weatherdata.stations(AUSTIN, "c"), AUSTIN["name"]),
                             [("Taylor", 20, "Rain", "E 19 km/h")])

    def test_phase_uses_local_day(self):
        data = {"phasedata": [dict(year=2027, month=1, day=1, time="02:00", phase="First Quarter")]}
        central = timezone(timedelta(hours=-6))
        with patch.object(weather, "_get", return_value=data):
            self.assertEqual(weatherdata.phases(date(2026, 12, 31), central), [("First", "2026-12-31")])
            self.assertEqual(weatherdata.phases(date(2027, 1, 1), central), [])

    def test_climate_requires_local_station_and_date(self):
        day = date(2026, 12, 30)
        reports = [dict(AUSTIN, code="KAUS")]
        text = ("CLIAUS\nCLIMATE SUMMARY FOR DECEMBER 30 2026\n"
                " MAXIMUM 65 2:50 PM 86 2024 62 3\n MINIMUM 37 7:16 AM 19 1983 37 0\n")
        response = [{"@graph": [{"id": "test"}]}, {"productText": text}]
        with patch.object(weather, "_get", side_effect=response * 2):
            self.assertIsNone(weatherdata.climate(dict(AUSTIN, lat=35), reports, day))
            self.assertIsNone(weatherdata.climate(AUSTIN, reports, day + timedelta(days=1)))
            climate = weatherdata.climate(AUSTIN, reports, day)
            self.assertEqual(climate["high"], [86, 2024, 62])
            self.assertEqual(climate["low"], [19, 1983, 37])

    def radar(self):
        tile = pygame.Surface((512, 512), pygame.SRCALPHA)
        red = tile.copy()
        red.fill((193, 0, 0, 255))
        now = int(time.time())
        data = {"radar": {"past": [{"time": now-600, "path": "/a"}, {"time": now, "path": "/b"}]}}
        with patch.object(weather, "_get", return_value=data), \
                patch.object(weathermap, "_tile", side_effect=[tile, tile, red, tile, red]) as load:
            result = weathermap.radar(AUSTIN)
            self.assertEqual(weathermap.radar(AUSTIN, result)["frames"], result["frames"])
            self.assertIsNone(weathermap.radar(AUSTIN))
            self.assertEqual(load.call_count, 5)
        self.assertEqual(weathermap.levels(result["frames"][0][1]), bytes(128*76))
        self.assertEqual(weathermap.levels(result["frames"][1][1]), bytes([5])*(128*76))
        return result

    def test_radar_band_and_safe_area(self):
        radar = self.radar()
        area = pygame.Rect(72, 72, 496, 336)
        host = SimpleNamespace(area=area, app=None, inset=True)
        with patch.object(weather, "load_cache", return_value={}):
            saver = Saver(host, {})
        saver.reply = dict(forecast(), radar=radar, stations=[dict(name="Taylor", sky="Rain", temp=68,
                           wind="E 12 mph", time=time.time(), lat=30.57, lon=-97.44, code="KXYZ")])
        saver.place = dict(AUSTIN, name="A very long city name " * 4)
        saver.fetched = time.time()
        saver._pages()
        self.assertEqual(saver.pages[-1], "radar")
        screen = pygame.Surface((641, 480))
        previous = screen.copy()
        for t in (0, .2, 5, 15, 30, 45, 60, 75, 75.2, 75.5, 90, 105, 106.5, 107, 120, 240):
            self.assertTrue(saver.update(t*1000, t))
            saver.draw(screen)
            self.assertTrue(area.contains(saver.safe.move(saver.off)))
            for _, rect in saver.icons:
                self.assertTrue(saver.panel.contains(rect))
            band = saver.band()
            if band:
                previous.blit(screen, band, band)
                self.assertTrue(pygame.image.tobytes(screen, "RGB") == pygame.image.tobytes(previous, "RGB"), t)
            previous.blit(screen, (0, 0))
        radar["frames"][-1] = (time.time() - weathermap.MAX_AGE - 1, "")
        saver.update(241000, 241)
        self.assertEqual(saver.pages[-1], "precip")

    def test_map_failure_does_not_replace_forecast(self):
        host = SimpleNamespace(area=pygame.Rect(40, 36, 560, 408), inset=False,
                               app=SimpleNamespace(post=lambda fn: fn()))
        grid = {"hours": ["6 PM"], "cells": [[[.1]] * 2] * 2}
        with patch.object(weather, "load_cache", return_value={}), patch.object(weather, "save_cache"), \
                patch.object(weatherdata, "stations", side_effect=OSError), \
                patch.object(weatherdata, "outlook", side_effect=OSError), \
                patch.object(weatherdata, "phases", side_effect=OSError), \
                patch.object(weathermap, "radar", side_effect=OSError), \
                patch.object(weather, "fetch_grid", return_value=grid), \
                patch("batoplex.savers.weather.threading.Thread",
                      side_effect=lambda target, daemon: SimpleNamespace(start=target)):
            saver = Saver(host, {})
            saver._fetched((AUSTIN, "f", forecast(), None))
            saver.update(0, 0)
            self.assertEqual(saver.grid, grid)
            self.assertEqual(saver.pages[-1], "precip")
            self.assertEqual(saver.temp, "65°F")

    def test_visibility_in_both_units(self):
        host = SimpleNamespace(area=pygame.Rect(40, 36, 560, 408), inset=True, app=None)
        with patch.object(weather, "load_cache", return_value={}):
            saver = Saver(host, {})
        for units, measure, distance, expected in (("f", "ft", 5280, "1.0 mi"), ("c", "m", 1500, "1.5 km")):
            saver.reply = forecast()
            saver.reply["current"]["visibility"] = distance
            saver.reply["current_units"] = {"visibility": measure}
            saver.units = units
            saver._pages()
            self.assertIn(("Visibility", expected), saver.rows)
