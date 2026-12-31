"""Check Weather with delayed, invalid and incomplete reports."""
import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame  # noqa: E402

from batoplex import config, saveropts, tokens, weather  # noqa: E402
from batoplex.savers.weather import Saver  # noqa: E402
from batoplex.screens.saverset import PreviewBox  # noqa: E402

AUSTIN = {"name": "Austin", "lat": 30.27, "lon": -97.74, "country": "US"}


def forecast():
    return {"current": {"time": "2026-12-30T18:00", "temperature_2m": 65},
            "hourly": {"time": ["2026-12-30T18:00", "2026-12-30T19:00"],
                       "temperature_2m": [65, 63]}}


class WeatherCache(unittest.TestCase):
    def test_bad_update_preserves_last_good_report(self):
        host = SimpleNamespace(area=pygame.Rect(40, 36, 560, 408), inset=True, app=None)
        with patch.object(weather, "load_cache", return_value={}), patch.object(weather, "save_cache") as save:
            saver = Saver(host, {})
            good = forecast()
            saver._fetched((AUSTIN, "f", good, None))
            save.reset_mock()
            bad_reports = [{}, {"error": True}, {"current": {"temperature_2m": None}},
                           {"current": {"temperature_2m": "unavailable"}},
                           {"current": {"temperature_2m": 23, "weather_code": "invalid"}},
                           {"current": {"temperature_2m": float("nan")}}]
            for report in bad_reports:
                with self.subTest(report=report):
                    saver._fetched((AUSTIN, "f", report, None))
                    self.assertIs(saver.reply, good)
                    self.assertEqual(saver.temp, "65°F")
                    self.assertGreater(saver.next_try, 0)
                    save.assert_not_called()
            saver._fetched((AUSTIN, "f", {"current": {"temperature_2m": 0}}, None))
            self.assertEqual(saver.temp, "0°F")
            self.assertEqual(saver.next_try, 0)
            save.assert_called_once()

    def test_invalid_time_is_not_saved_or_reused(self):
        host = SimpleNamespace(area=pygame.Rect(40, 36, 560, 408), inset=True, app=None)
        bad = forecast()
        bad["hourly"]["time"][1] = None
        cache = {}
        with patch.object(weather, "load_cache", return_value=cache), \
                patch.object(weather, "save_cache") as save:
            saver = Saver(host, {})
            saver._fetched((AUSTIN, "f", forecast(), None))
            save.reset_mock()
            saver._fetched((AUSTIN, "f", bad, None))
            self.assertEqual(saver.temp, "65°F")
            self.assertGreater(saver.next_try, 0)
            invalid_day = dict(forecast(), daily={"time": ["2026-12-30"], "sunrise": ["invalid"]})
            saver._fetched((AUSTIN, "f", invalid_day, None))
            save.assert_not_called()
            cache["reply"] = bad
            reopened = Saver(host, {})
            self.assertIsNone(reopened.reply)
            self.assertEqual(reopened.pages, ["none"])

    def test_closed_preview_ignores_old_location_response(self):
        settings = dict(config.DEFAULTS, safe=tokens.SAFE)
        app = SimpleNamespace(settings=settings, src_gen=0, secrets={})
        box = PreviewBox(app)
        saveropts.put(settings, "weather", "place", "custom")
        with patch.object(weather, "load_cache", return_value={}), \
                patch.object(weather, "save_cache") as save:
            saveropts.put_extra(settings, "weather", "where", AUSTIN)
            box.show("weather")
            previous = box.sv.impl
            other = dict(AUSTIN, name="Other", lat=31)
            saveropts.put_extra(settings, "weather", "where", other)
            box.show("weather")
            box.sv.impl._fetched((other, "f", forecast(), None))
            previous._fetched((AUSTIN, "f", forecast(), None))
            save.assert_called_once()
            self.assertEqual(save.call_args.args[0]["place"], other)

    def test_missing_rain_and_zero_rain_are_distinct(self):
        host = SimpleNamespace(area=pygame.Rect(40, 36, 560, 408), inset=True, app=None)
        reports = [{"hourly": {"time": ["2026-12-30T15:00", "2026-12-30T16:00"],
                               "precipitation": [None, 0]}}] * 35
        with patch.object(weather, "load_cache", return_value={}), \
                patch.object(weather, "_get", return_value=reports):
            saver = Saver(host, {})
            saver.grid = weather.fetch_grid(AUSTIN, "f")
        self.assertEqual(saver.grid["cells"][0][0], [None, 0])
        saver.name = AUSTIN["name"]
        saver.frames = []
        saver._map(saver.frame.copy(), "precip")
        self.assertEqual(saver.frames[0], (None, "3 PM"))
        self.assertIsNotNone(saver.frames[1][0])
        self.assertEqual(saver.frames[1][1], "4 PM")
        saver.frames = []
        saver.grid["hours"] = ["3 PM"]
        with patch.object(saver, "_message") as unavailable:
            saver._map(saver.frame.copy(), "precip")
            unavailable.assert_called_once()
            self.assertFalse(saver.frames)

    def test_missing_measurements_do_not_change_neighboring_samples(self):
        grid = {"hours": ["3 PM"], "cells": [[[None], [0]], [[0.5], [0.5]]]}
        frame, = weather.grid_frames(grid, "c", 3, 3)
        self.assertEqual(frame[0], weather.NO_SAMPLE)
        self.assertEqual(frame[4], weather.NO_SAMPLE)
        self.assertEqual(frame[2], 0)
        self.assertEqual(frame[6:], bytes([2, 2, 2]))
