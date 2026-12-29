import os
import tempfile
import unittest
from unittest import mock

from batoplex import config, inputs
from batoplex.app import App
from batoplex.screens.system import SignOutErrorScreen


class TestSignOut(unittest.TestCase):
    def setUp(self):
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        env = mock.patch.dict(os.environ, BATOPLEX_HOME=home.name)
        env.start()
        self.addCleanup(env.stop)
        self.secrets = config.Secrets()
        self.secrets.set(user_token="account", server_token="server", server_url="https://example.invalid",
                         profile={"token": "profile"}, login_id="login")

    def assert_signed_out(self, secrets):
        for key in ("user_token", "server_token", "profile", "login_id"):
            self.assertIsNone(secrets.get(key), key)

    def test_full_disk_allows_removal_without_replacement(self):
        with self.assertLogs("batoplex.config", "WARNING"), \
                mock.patch.object(config, "atomic_write", side_effect=OSError("disk full")):
            self.assertTrue(self.secrets.clear_login())
            self.assertFalse(os.path.exists(self.secrets.path))
            self.assertTrue(self.secrets.clear_login())  # Already absent.
        self.assert_signed_out(config.Secrets())

    def test_read_only_disk_blocks_new_sign_in_until_retry(self):
        app = App.__new__(App)
        app.pre = None
        app.settings = config.Settings()
        app.secrets = self.secrets
        app.images = app.saver = None
        app.src_gen = 0
        app._drop_old_caches = mock.Mock()
        self.addCleanup(lambda: app.images and app.images.close())
        app.start_signin = mock.Mock()
        app.confirm_exit = mock.Mock()
        with self.assertLogs("batoplex.config", "WARNING"), \
                mock.patch.object(config, "atomic_write", side_effect=PermissionError()), \
                mock.patch.object(os, "unlink", side_effect=PermissionError()):
            app.sign_out()
        self.assert_signed_out(app.secrets)
        self.assertEqual(config.Secrets().get("user_token"), "account")
        self.assertTrue(app.sources.local_images)
        self.assertFalse(os.path.isdir(os.path.join(config.data_dir(), "cache", "none")))
        app.start_signin.assert_not_called()
        self.assertIsInstance(app.top, SignOutErrorScreen)
        app.top.handle(inputs.BACK)
        app.confirm_exit.assert_called_once_with()
        app.top.handle(inputs.OK)
        app.start_signin.assert_called_once_with()
        self.assert_signed_out(config.Secrets())
