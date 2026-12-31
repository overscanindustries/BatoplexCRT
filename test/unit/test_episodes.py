import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(__file__))
os.environ.setdefault("BATOPLEX_HOME", tempfile.mkdtemp())
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

from batoplex import config, inputs  # noqa: E402
from batoplex.model import Item  # noqa: E402
from batoplex.screens import Screen  # noqa: E402
from batoplex.screens.episodes import EpisodeScreen  # noqa: E402


class Prov:
    def __init__(self):
        self.fail_seasons, self.fail_eps = True, True

    def seasons(self, show_id):
        if self.fail_seasons:
            raise Exception("network: timed out")
        return [Item("s1", "season", "Season 1", index=1)]

    def episodes(self, sid):
        if self.fail_eps:
            raise Exception("network: timed out")
        return [Item("e1", "episode", "Pilot", index=1)]


class Sources:
    def __init__(self, p):
        self.p = p

    def provider(self, sid):
        return self.p


class App:
    def __init__(self, p):
        self.settings = config.Settings(os.path.join(tempfile.mkdtemp(), "s.json"))
        self.sources = Sources(p)

    def pop(self):
        pass


def sync(self, fn, done, fail=None):
    try:
        r = fn()
    except Exception as e:
        fail(e)
        return
    done(r)


class TestEpisodes(unittest.TestCase):
    def setUp(self):
        self.real = Screen.run_bg
        Screen.run_bg = sync

    def tearDown(self):
        Screen.run_bg = self.real

    def test_horizontal_moves_keep_episode_and_season_identity(self):
        from unittest.mock import Mock
        eps = [Item(str(i), "episode", str(i), index=i, season_id="s1", watched=i < 3,
                    art="art%d" % i) for i in range(1, 9)]
        provider = Prov()
        provider.fail_seasons = False
        provider.episodes = lambda _sid: eps
        app = App(provider)
        app.play = Mock()
        app.open_menu = Mock()
        scr = EpisodeScreen(app, "show", "Show", focus_episode=eps[5])
        self.assertIs(scr.episode, eps[5])
        scr.handle(inputs.RIGHT)
        self.assertIs(scr.episode, eps[6])
        self.assertEqual(scr.art, eps[5].art)
        scr.handle(inputs.UP)
        self.assertTrue(scr.in_tabs)
        scr.handle(inputs.DOWN)
        scr.handle(inputs.LEFT)
        scr.handle(inputs.OK)
        app.play.assert_called_once_with(eps[5], resume=True)
        scr.handle(inputs.DOWN)
        app.open_menu.assert_called_once_with()
        scr = EpisodeScreen(app, "show", "Show")
        self.assertIs(scr.episode, eps[2])
        scr.handle(inputs.UP)
        scr.handle(inputs.UP)
        self.assertTrue(scr.in_title)
        scr.follow(eps[-1].id)
        self.assertFalse(scr.in_title or scr.in_tabs)
        self.assertEqual(scr._start(scr.focus["s1"], len(eps)), len(eps) - 3)

    def test_return_to_empty_season_while_another_is_loading(self):
        provider = Prov()
        provider.fail_seasons = False
        provider.episodes = lambda _sid: []
        scr = EpisodeScreen(App(provider), "show", "Show")
        scr.seasons.append(Item("s2", "season", "Season 2", index=2))
        pending = []
        scr.run_bg = lambda fn, done, fail: pending.append(done)
        scr.handle(inputs.RB)
        self.assertTrue(scr.loading)
        scr.handle(inputs.LB)
        self.assertFalse(scr.loading)
        pending.pop()([Item("e2", "episode", "Next")])
        self.assertIsNone(scr.episode)
        self.assertFalse(scr.loading)

    def test_failed_load_input_and_retry(self):
        p = Prov()
        scr = EpisodeScreen(App(p), "show", "Show")
        for a in (inputs.DOWN, inputs.UP, inputs.LB, inputs.RB, inputs.X, inputs.Y):
            scr.handle(a)                             # no season: nothing may raise
        p.fail_seasons = False
        scr.handle(inputs.OK)                         # retry: seasons load, episodes fail
        self.assertEqual(len(scr.seasons), 1)
        self.assertTrue(scr.error)
        scr.handle(inputs.DOWN)
        p.fail_eps = False
        scr.handle(inputs.OK)
        self.assertEqual(scr.episode.title, "Pilot")
        self.assertIsNone(scr.error)


if __name__ == "__main__":
    unittest.main()
