import json
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from batoplex import airplay, inputs


class AirPlayTests(unittest.TestCase):
    def setUp(self):
        self.app = SimpleNamespace(playing=False, music=SimpleNamespace(active=True, state="paused"),
                                   audio=SimpleNamespace(owner="music"), playback=Mock())
        with patch.object(airplay.config, "data_dir", return_value="/nonexistent"):
            self.out = airplay.AirPlay(self.app)
        self.out.settings = {"host": "test"}
        self.out.rooms = {"1": "Kitchen", "2": "Bedroom"}

    def test_multiple_rooms(self):
        for key in ("1", "2"):
            self.out.change(key, inputs.OK)
        self.out.change("2", inputs.RIGHT)
        self.assertEqual(self.out.selected, {"1": 15, "2": 20})
        self.out.change("1", inputs.OK)
        self.assertEqual(self.out.selected, {"2": 20})
        self.out.change("off", inputs.OK)
        self.assertFalse(self.out.selected)

    def test_stop_drops_rooms_and_pause_keeps_them(self):
        self.out.change("1", inputs.OK)
        self.out.tick()
        self.assertTrue(self.out.selected)
        self.app.music.active = False
        self.out.tick()
        self.assertFalse(self.out.selected)

    def test_delay_reset(self):
        self.app.playing = True
        self.app.playback.paused = True
        self.out.change("1", inputs.OK)
        self.out.tick()
        self.app.playback.s.mpv.set.assert_called_with("audio-delay", -0.55)
        self.out.change("off", inputs.OK)
        self.out.tick()
        self.app.playback.s.mpv.set.assert_called_with("audio-delay", 0)

    def test_only_matching_process(self):
        nodes = [{"id": 5, "info": {"props": {"application.process.id": 42}}},
                 {"id": 7, "info": {"props": {"client.id": 5, "object.serial": 17,
                                             "media.class": "Stream/Output/Audio"}}}]
        with patch.object(airplay.subprocess, "check_output", return_value=json.dumps(nodes)):
            self.assertEqual(airplay.stream_id(42), 17)
            self.assertIsNone(airplay.stream_id(43))

    def test_sync_offset(self):
        self.assertIn(("sync", "TV Speaker Sync: 550 ms"), self.out.rows())
        with patch.object(airplay.config, "atomic_write") as write:
            self.out.change("sync", inputs.RIGHT)
            self.assertEqual(self.out.local_ms, 560)
            write.assert_called_once()
            self.out.change("delay", inputs.LEFT)
            self.assertEqual(self.out.local_ms, 560)
            self.assertAlmostEqual(self.out.delay, .50)

    def test_local_route_restored_after_network_error(self):
        loop = Mock()
        loop.poll.return_value = None
        destinations = []

        def nodes(kind):
            if kind == "sinks":
                return {"50": "room", "70": "batoplex_sync_57"}
            return {"57": destinations[-1] if destinations else "50"}

        def command(args, **kw):
            if args[0] == "pw-dump":
                return json.dumps([{"id": 42, "type": "PipeWire:Interface:Node",
                                    "info": {"props": {"object.serial": 57}}}])
            self.assertEqual(args[3:5], ["42", "target.object"])
            destinations.append(args[5])

        with patch.object(airplay, "audio_nodes", side_effect=nodes), \
                patch.object(airplay.subprocess, "check_output", side_effect=command), \
                patch.object(airplay.subprocess, "Popen") as spawn:
            spawn.return_value.__enter__.return_value = loop
            with self.assertRaises(ConnectionError):
                with airplay.local_route(57, 550) as (name, _):
                    self.assertEqual(name, "batoplex_sync_57")
                    raise ConnectionError()
            self.assertIn("0.55", spawn.call_args.args[0])
            self.assertEqual(destinations, ["70", "50"])
            loop.terminate.assert_called_once()

    def test_music_panel(self):
        from batoplex import draw, tokens
        self.app.settings = {"safe": tokens.SAFE}
        self.app.top = Mock()
        self.app.overlay = Mock()
        with patch.object(self.out, "discover"):
            self.out.open_music()
        menu = self.app.overlay.call_args.args[0]
        menu.focus = 1
        menu.handle(inputs.OK)
        self.assertEqual(menu.rows[1], ("1", "Kitchen  15%"))
        menu.handle(inputs.LEFT)
        self.assertEqual(menu.rows[1], ("1", "Kitchen  10%"))
        with patch.object(menu, "draw_under"), patch.object(draw, "menu_panel") as panel:
            menu.draw(None)
        self.assertIn("Kitchen  10%", panel.call_args.args[3])
