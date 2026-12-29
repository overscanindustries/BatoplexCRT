import json
import os
import tempfile
import unittest
from unittest.mock import Mock, patch

from batoplex import config
from batoplex.app import App


class LoginSettingsTest(unittest.TestCase):
    def setUp(self):
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        env = patch.dict(os.environ, BATOPLEX_HOME=home.name)
        env.start()
        self.addCleanup(env.stop)

    def app(self):
        app = App.__new__(App)
        app.settings = config.Settings()
        app.secrets = config.Secrets()
        app._count_home_users = Mock()
        app._use_none = Mock()
        app.start_signin = Mock()
        app.enter_stored = Mock()
        app.replace = Mock()
        return app

    def link(self, app, token):
        app.secrets.set(user_token=token, server_token="server", server_url="https://example.invalid",
                        profile={"uuid": token, "admin": True, "protected": True}, home_users_n=2)
        with patch("batoplex.screens.profile.ProfileScreen") as picker:
            app.start()
            picker.assert_called_once_with(app, at_launch=True)
        app.enter_stored.assert_not_called()

    def test_restart_retains_only_the_selected_profiles_preferences(self):
        app = self.app()
        self.link(app, "first")
        app.settings.add_recent_search("one")
        app.settings["auto_sign_in"] = True
        app.settings.save()
        app.secrets.set(user_token="first")
        again = self.app()
        again.start()
        again.enter_stored.assert_called_once_with()
        self.assertEqual(again.settings.recent_searches(), ["one"])
        again.settings.profile = "child"
        self.assertFalse(again.settings["auto_sign_in"])
        self.assertEqual(again.settings.recent_searches(), [])

    def test_signout_clears_all_profiles_but_keeps_device_settings(self):
        app = self.app()
        self.link(app, "first")
        app.settings["flicker_filter"] = "light"
        for profile in ("default", "child"):
            app.settings.profile = profile
            app.settings.add_recent_search("private")
            app.settings["auto_sign_in"] = True
        app.settings.save()
        app.sign_out()
        again = self.app()
        self.link(again, "second")
        self.assertEqual(again.settings["flicker_filter"], "light")
        for profile in ("default", "child"):
            again.settings.profile = profile
            self.assertFalse(again.settings["auto_sign_in"])
            self.assertEqual(again.settings.recent_searches(), [])

    def test_stale_settings_cannot_enable_auto_sign_in_after_a_failed_write(self):
        app = self.app()
        self.link(app, "first")
        app.settings.add_recent_search("private")
        app.settings["auto_sign_in"] = True
        app.settings.save()
        with patch.object(app.settings, "save", return_value=False):
            app.sign_out()
        again = self.app()
        self.assertTrue(again.settings["auto_sign_in"])  # The stale file is still present.
        self.link(again, "second")
        self.assertEqual(again.settings.recent_searches(), [])
        self.assertFalse(again.settings["auto_sign_in"])

    def test_upgrade_drops_unbound_history_and_auto_sign_in(self):
        app = self.app()
        app.settings["auto_sign_in"] = True
        app.settings.add_recent_search("legacy")
        app.settings.save()
        with open(app.secrets.path, "w") as f:
            json.dump({"user_token": "old", "server_token": "server"}, f)
        again = self.app()
        self.link(again, "old")
        self.assertFalse(again.settings["auto_sign_in"])
        self.assertEqual(again.settings.recent_searches(), [])
