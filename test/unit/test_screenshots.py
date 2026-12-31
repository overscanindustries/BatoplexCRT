"""The documentation tool keeps server data out of the reusable selection."""
import json
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from batoplex.model import Item, Logo
from tools import screenshots


class ScreenshotTests(unittest.TestCase):
    def test_record_only_keeps_display_fields_and_local_art_keys(self):
        def media(kind, title, year):
            return Item("private-id", kind, title, year, watched=True, view_offset_ms=5000,
                        server_id="private-server", poster="private-path", logo=Logo(None, "private-key"),
                        extra={"raw": {"token": "private-token"}, "people": []})

        movies = [media("movie", *v) for v in screenshots.MOVIES]
        shows = [media("show", *v) for v in screenshots.SHOWS]
        provider = SimpleNamespace(details=lambda item: item, extras=lambda item: [],
                                   seasons=lambda sid: [Item("private-season", "season", "Season 1", index=1)],
                                   episodes=lambda sid: [media("episode", "Pilot", 1998)])
        refs = {}
        with patch.object(screenshots, "select", return_value=(movies, shows)):
            data = screenshots.record(provider, refs)
        saved = json.dumps(data)
        for field in ("private-", "watched", "view_offset_ms", "server_id", "token"):
            self.assertNotIn(field, saved)
        self.assertEqual(refs[data["movies"][0]["poster"]], "private-path")
        self.assertEqual(refs[data["shows"][0]["logo"]].key, "private-key")

    def test_select_matches_type_year_and_order_across_pages(self):
        film = Item("film", "movie", "Title", 1981)
        remake = Item("remake", "movie", "Title", 2020)
        series = Item("series", "show", "Title", 1981)
        pages = [[remake, series], [film]]
        provider = SimpleNamespace(libraries=lambda: [1], section_type=lambda lib: "movie",
                                   library_page=lambda lib, sort, f, start, n: (pages.pop(0), 3))
        with patch.object(screenshots, "MOVIES", [("Title", 1981), ("Title", 2020)]), \
                patch.object(screenshots, "SHOWS", [("Title", 1981)]):
            self.assertEqual(screenshots.select(provider), ([film, remake], [series]))
