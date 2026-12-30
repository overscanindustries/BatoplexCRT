import os
import sys
import tempfile
import types
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(__file__))
os.environ.setdefault("BATOPLEX_HOME", tempfile.mkdtemp())
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

from batoplex import account, config, inputs, plex  # noqa: E402
from batoplex.app import App as RealApp  # noqa: E402
from batoplex.screens import Screen  # noqa: E402
from batoplex.screens import profile as prof_mod  # noqa: E402


def sync_run_bg(self, fn, done, fail=None):
    try:
        r = fn()
    except Exception as e:
        if fail:
            fail(e)
        return
    done(r)


class TestSwitchUser(unittest.TestCase):
    def setUp(self):
        self.real = plex._request
        self.urls = []
        self.who = None                 # None: whoami works; else the exception it raises
        self.switch = None

        def req(url, h, method="GET", **k):
            self.urls.append(url)
            if "/switch" in url:
                if self.switch:
                    raise self.switch
                return {"authToken": "user-tok"}
            if url.endswith("/api/v2/user"):
                if self.who:
                    raise self.who
                return {"uuid": "o"}
            return {}
        plex._request = req

    def tearDown(self):
        plex._request = self.real

    def kind(self, user, pin):
        with self.assertRaises(account.SwitchError) as cm:
            account.switch_user("cid", "acct", user, pin)
        return cm.exception.kind

    def test_refused_pin_is_pin_when_the_account_is_fine(self):
        u = {"uuid": "k", "protected": True}
        self.switch = plex.AuthError("HTTP 401")
        self.assertEqual(self.kind(u, "1111"), "pin")
        self.switch = plex.PlexError("HTTP 403 for x")
        self.assertEqual(self.kind(u, "1111"), "pin")

    def test_refused_with_an_expired_account_is_auth(self):
        self.switch = plex.AuthError("HTTP 401")
        self.who = plex.AuthError("HTTP 401")
        self.assertEqual(self.kind({"uuid": "k", "protected": True}, "1111"), "auth")
        self.assertEqual(self.kind({"uuid": "k"}, None), "auth")

    def test_network_is_other(self):
        self.switch = plex.PlexError("network: down")
        self.assertEqual(self.kind({"uuid": "k"}, "1111"), "other")

    def test_id_when_no_uuid(self):
        self.assertEqual(account.switch_user("cid", "acct", {"id": 42}), "user-tok")
        self.assertIn("/home/users/42/switch", self.urls[-1])


class Secrets:
    def __init__(self, **v):
        self.v = v

    def get(self, k, default=None):
        return self.v.get(k, default)

    def set(self, **kw):
        self.v.update(kw)


class App:
    note_users = RealApp.note_users

    def __init__(self, **secrets):
        self.settings = config.Settings(os.path.join(tempfile.mkdtemp(), "s.json"))
        self.secrets = Secrets(client_id="cid", user_token="acct", **secrets)
        self.stack, self.entered, self.switched = [], 0, []

    @property
    def top(self):
        return self.stack[-1]

    def push(self, s):
        self.stack.append(s)

    def pop(self):
        self.stack.pop()

    def enter_stored(self):
        self.entered += 1

    def switch_profile(self, user, pin, screen):
        self.switched.append((user, pin))


class TestPicker(unittest.TestCase):
    def setUp(self):
        self.real_bg, self.real_users = Screen.run_bg, account.home_users
        self.held = []
        held = self.held

        def later(scr, fn, done, fail=None):       # results arrive after the push, as posts do
            held.append((fn, done, fail))
            while scr in getattr(scr.app, "stack", []) and held:
                sync_run_bg(scr, *held.pop(0))
        Screen.run_bg = later

        def down(cid, tok):
            raise plex.PlexError("network: down")
        account.home_users = down

    def tearDown(self):
        Screen.run_bg, account.home_users = self.real_bg, self.real_users

    def picker(self, app):
        p = prof_mod.ProfileScreen(app, at_launch=True)
        app.push(p)
        while self.held:
            sync_run_bg(p, *self.held.pop(0))
        return p

    def test_picker_refreshes_pin_before_offline_launch(self):
        for identity in ({"uuid": "7"}, {"id": 7}):
            app = App(server_token="st", profile={"uuid": "7", "protected": False, "token": "t"})
            offline = account.home_users
            account.home_users = lambda cid, tok: [dict(identity, protected=True, title="Kid")]
            self.picker(app)
            account.home_users = offline
            self.assertEqual(app.secrets.get("profile")["token"], "t")
            self.assertEqual(self.picker(app).users, [])
            app.note_users([dict(identity, protected=False)])
            self.assertTrue(self.picker(app).users)

    def test_removed_profile_has_no_offline_entry(self):
        app = App(server_token="st", profile={"uuid": "old", "protected": False})
        app.note_users([{"uuid": "other", "protected": False}])
        self.assertEqual(self.picker(app).users, [])

    def test_offline_owner_requires_verified_pin_status(self):
        for profile in (None, {"admin": True}, {"admin": True, "protected": None}):
            app = App(server_token="st", profile=profile)
            p = self.picker(app)
            self.assertEqual(p.users, [])
            p.handle(inputs.OK)
            self.assertEqual(app.entered, 0)

    def test_offline_verified_owner_continues(self):
        app = App(server_token="st", profile={"admin": True, "protected": False})
        p = self.picker(app)
        self.assertEqual(len(p.users), 1)
        p.handle(inputs.OK)
        self.assertEqual(app.entered, 1)

    def test_single_owner_rechecks_pin_before_entry(self):
        app = App(server_token="st", profile={"uuid": "o", "admin": True, "protected": False})
        account.home_users = lambda cid, tok: [{"uuid": "o", "admin": True, "protected": True}]
        p = self.picker(app)
        p.handle(inputs.OK)
        self.assertIsInstance(app.top, prof_mod.PinScreen)
        self.assertEqual(app.entered, 0)
        account.home_users = lambda cid, tok: [{"uuid": "o", "admin": True, "protected": False}]
        self.picker(app)
        self.assertEqual(app.entered, 1)

    def test_offline_protected_profile_has_no_entry(self):
        for prof in ({"uuid": "k", "title": "Kid", "protected": True, "token": "t"},
                     {"uuid": "o", "title": "Owner", "admin": True, "protected": True}):
            app = App(server_token="st", profile=prof)
            p = self.picker(app)
            self.assertEqual(p.users, [])
            p.handle(inputs.OK)
            self.assertEqual(app.entered, 0)

    def test_refused_account_signs_out(self):
        def refused(cid, tok):
            raise plex.AuthError("HTTP 401")
        account.home_users = refused
        app = App(server_token="st")
        app.signed_out = 0

        def so():
            app.signed_out += 1
        app.sign_out = so
        self.picker(app)
        self.assertEqual(app.signed_out, 1)

    def test_offline_without_server_token_has_no_entry(self):
        self.assertEqual(self.picker(App()).users, [])

    def test_errors_reach_the_pin_pad(self):
        app = App(server_token="st")
        p = self.picker(app)
        p.users = [{"uuid": "k", "title": "Kid", "protected": True}]
        p.handle(inputs.OK)
        pad = app.top
        for d in "1234":
            pad.handle("d" + d)
        self.assertEqual(app.switched[-1][1], "1234")
        p.switch_failed("other", "Can't switch user: network")
        self.assertEqual((pad.digits, pad.msg), ("", "Can't switch user: network"))
        self.assertFalse(p.busy)
        pad.handle("d5")
        self.assertEqual(pad.digits, "5")
        pad.handle(inputs.BACKSPACE)
        self.assertEqual(pad.digits, "")
        app.pop()                                 # the pad closed while it checked
        p.busy = True
        p.switch_failed("pin", "Incorrect PIN")
        self.assertEqual((p.busy, p.error), (False, "Incorrect PIN"))


class TestProfileSignIn(unittest.TestCase):
    def test_unknown_pin_status_never_means_unprotected(self):
        for users in ([], [{"id": 1}], [{"id": 1, "protected": "unknown"}]):
            replies = [{"users": users}, b'<MediaContainer><User id="1"/></MediaContainer>', {}]
            with mock.patch.object(plex, "_request", side_effect=replies), self.assertRaises(plex.PlexError):
                account.home_users("cid", "token")

    def test_account_outside_plex_home(self):
        with mock.patch.object(plex, "_request", side_effect=[
                plex.PlexError("no list"), plex.PlexError("no list"),
                {"uuid": "owner", "home": False, "protected": False}]):
            users = account.home_users("cid", "token")
        self.assertEqual(len(users), 1)
        self.assertTrue(users[0]["admin"])
        self.assertFalse(users[0]["protected"])

    def test_failed_lookup_blocks_server_discovery_until_retry(self):
        app = RealApp.__new__(RealApp)
        with tempfile.TemporaryDirectory() as d:
            app.settings = config.Settings(os.path.join(d, "settings.json"))
            app.secrets = config.Secrets(os.path.join(d, "auth.json"))
            app.src_gen = 1
            app._use = mock.Mock()
            app.replace = mock.Mock()
            app._pick_server = mock.Mock(return_value="https://example.invalid")
            screen = types.SimpleNamespace(run_bg=lambda w, d, f: sync_run_bg(None, w, d, f))
            owner = {"uuid": "o", "admin": True, "protected": True}
            server = {"id": "s", "name": "Test", "token": "test-token"}
            with mock.patch.object(account, "home_users", side_effect=[plex.PlexError("timeout"), [owner]]), \
                    mock.patch.object(plex, "discover_servers", return_value=[server]) as discover, \
                    mock.patch.object(prof_mod, "ProfileScreen") as picker:
                app.finish_signin("account", screen)
                self.assertIn("Plex Home users", screen.error)
                self.assertFalse(screen.finding)
                self.assertIsNone(app.secrets.get("server_token"))
                discover.assert_not_called()
                app.replace.assert_not_called()
                app.finish_signin(screen.token, screen)
                picker.assert_called_once_with(app, at_launch=True)
                app.replace.assert_called_once_with(picker.return_value)
                app._use.assert_not_called()


class TestSwitchProfile(unittest.TestCase):
    def run_switch(self, user, pin):
        calls = []
        real = account.switch_user

        def sw(cid, tok, u, p=None):
            calls.append(p)
            raise account.SwitchError("pin", "HTTP 401")
        account.switch_user = sw
        try:
            fake = types.SimpleNamespace(secrets=Secrets(client_id="cid", user_token="acct"),
                                         src_gen=1)
            scr = types.SimpleNamespace(run_bg=lambda w, d, f: sync_run_bg(None, w, d, f),
                                        failed=[])
            scr.switch_failed = lambda k, m: scr.failed.append(k)
            RealApp.switch_profile(fake, user, pin, scr)
        finally:
            account.switch_user = real
        return calls, scr.failed

    def test_protected_owner_pin_is_checked(self):
        calls, failed = self.run_switch({"uuid": "o", "admin": True, "protected": True}, "9999")
        self.assertEqual((calls, failed), (["9999"], ["pin"]))


class HomeServer(unittest.TestCase):
    """Which server is saved as home when the saved one does not answer."""
    OWN = {"id": "own", "name": "Mine", "token": "TO", "owned": True, "uris": ["https://own-relay"],
           "cands": [(1, "https://own-lan"), (4, "https://own-relay")]}
    SHARED = {"id": "sh", "name": "Theirs", "token": "TS", "owned": False, "uris": ["https://sh"],
              "cands": [(3, "https://sh")]}

    def setUp(self):
        self.up = {"sh": "https://sh"}
        self.listed = [self.SHARED, self.OWN]
        for p in (mock.patch.object(plex, "discover_servers", lambda cid, tok: list(self.listed)),
                  mock.patch.object(plex.PlexProvider, "load_sections", lambda p: [])):
            p.start()
            self.addCleanup(p.stop)
        d = tempfile.mkdtemp()
        app = self.app = RealApp.__new__(RealApp)
        app.secrets = config.Secrets(os.path.join(d, "auth.json"))
        app.settings = config.Settings(os.path.join(d, "s.json"))
        app.secrets.v.update(account_token="acct", home_server="own",
                             servers={"own": {"token": "TO", "url": "https://own-relay", "name": "Mine"}})
        app.src_gen, app.stack, app.source_key, app.used = 1, [], "home", []
        app._use = app.used.append
        app.replace = app._connect_others = lambda *a: None
        app.post = lambda fn: fn()

        def pick(cid, srv, override=""):
            if srv["id"] not in self.up:
                raise plex.PlexError("down")
            return self.up[srv["id"]]
        app._pick_server = pick

    def switch(self):
        scr = types.SimpleNamespace(run_bg=lambda w, d, f: sync_run_bg(None, w, d, f),
                                    switch_done=lambda: None)
        with mock.patch("batoplex.screens.home.HomeScreen"):
            self.app.switch_profile({"uuid": "o", "admin": True}, None, scr)

    def reconnect(self):
        home = types.SimpleNamespace(run_bg=lambda w, d, f: sync_run_bg(None, w, d, f),
                                     reload=lambda: None, library=None)
        self.app.stack.append(home)
        self.app.reconnect(home)

    def check(self, used, saved, url):
        self.assertEqual(self.app.used[-1].server_id, used)
        self.assertEqual(self.app.secrets.get("server_id"), saved)
        self.assertEqual(self.app.secrets.get("server_url"), url)

    def test_a_home_that_is_down_stays_the_saved_home(self):
        for path in (self.switch, self.reconnect):
            path()
            self.check("sh", "own", "https://own-relay")
            self.assertEqual(self.app.secrets.get("server_token"), "TO")
            self.assertEqual(self.app.used[-1].server_name, "Theirs")
            self.assertFalse(self.app.used[-1].migrate)
        self.up["own"] = "https://own-lan"               # it is back
        self.switch()
        self.check("own", "own", "https://own-lan")

    def test_a_home_the_account_lost_is_replaced(self):
        self.listed = [self.SHARED]
        for path in (self.switch, self.reconnect):
            self.app.secrets.v.update(home_server="own", servers={"own": {"token": "TO", "url": "u"}})
            path()
            self.check("sh", "sh", "https://sh")
            self.assertEqual(list(self.app.secrets.v["servers"]), ["sh"])


if __name__ == "__main__":
    unittest.main()
