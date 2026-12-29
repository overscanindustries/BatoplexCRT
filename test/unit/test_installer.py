import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from launcher import installer


class TestInstaller(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name).resolve()
        self.src, self.app, self.ports = root / "bundle", root / "app", root / "ports"
        self.release("one")

    def release(self, version):
        files = {}
        for name in sorted(installer.ROOT_FILES.union(installer.LAUNCHERS, {
                "batoplex/__main__.py", "fonts/regular.ttf", "art/batoplex-cover.png",
                "art/batoplex-logo.png", "batoplex/screens/user.py"})):
            path = self.src / name
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_text("BATOPLEX-LAUNCHER " + version)
            files[name] = hashlib.sha256(path.read_bytes()).hexdigest()
        (self.src / "FILES").write_text(json.dumps(files))

    def install(self):
        installer.install(self.src, self.app, self.ports)

    def snapshot(self):
        return {p: p.read_bytes() for d in (self.app, self.ports) for p in d.rglob("*") if p.is_file()}

    def test_foreign_directory_and_bad_marker(self):
        self.app.mkdir()
        other = self.app / "other"
        other.write_text("mine")
        with self.assertRaises(ValueError):
            self.install()
        (self.app / "INSTALLED").write_text("foreign")
        with self.assertRaises(ValueError):
            installer.remove(self.app, self.ports, False)
        self.assertEqual(other.read_text(), "mine")
        self.assertFalse(self.ports.exists())

    def test_both_uninstall_modes_preserve_unrelated_files(self):
        self.install()
        other = [self.app / "other", self.app / "batoplex/screens/notes.txt"]
        for file in other:
            file.write_text("mine")
        auth = self.app / "data/auth.json"
        auth.write_text("test")
        self.release("two")
        self.install()
        self.assertTrue((self.app / "VERSION").read_text().endswith("two"))
        installer.remove(self.app, self.ports, True)
        self.assertEqual(auth.read_text(), "test")
        self.install()
        installer.remove(self.app, self.ports, False)
        self.assertFalse(auth.exists())
        for file in other:
            self.assertEqual(file.read_text(), "mine")

    def test_failed_first_install_can_retry(self):
        (self.src / "fonts/regular.ttf").unlink()
        with self.assertRaises(OSError):
            self.install()
        self.release("two")
        self.install()
        installer.remove(self.app, self.ports, False)
        self.assertFalse(self.app.exists())

    def test_missing_file_and_checksum_failure_leave_working_copy(self):
        self.install()
        before = self.snapshot()
        self.release("two")
        font = self.src / "fonts/regular.ttf"
        font.unlink()
        with self.assertRaises(OSError):
            self.install()
        self.assertEqual(self.snapshot(), before)
        font.write_text("corrupt")
        with self.assertRaises(ValueError):
            self.install()
        self.assertEqual(self.snapshot(), before)

    def test_late_failure_restores_files_launchers_and_artwork(self):
        self.install()
        before = self.snapshot()
        self.release("two")
        replace = Path.replace

        def fail_once(src, dest):
            if dest == self.app / "INSTALLED" and not src.suffix:
                raise OSError("No space left")
            return replace(src, dest)

        with patch.object(Path, "replace", fail_once), self.assertRaises(OSError):
            self.install()
        self.assertEqual(self.snapshot(), before)

    def test_retry_after_interrupted_first_commit(self):
        replace = Path.replace

        def interrupt(src, dest):
            if dest == self.app / "INSTALLED":
                raise KeyboardInterrupt()
            return replace(src, dest)

        with patch.object(Path, "replace", interrupt), self.assertRaises(KeyboardInterrupt):
            self.install()
        self.install()
        self.assertTrue((self.app / "batoplex/__main__.py").is_file())

    def test_failed_rollback_can_resume_on_next_update(self):
        self.install()
        before = self.snapshot()
        self.release("two")
        replace = Path.replace

        def fail(src, dest):
            if dest == self.app / "INSTALLED":
                raise OSError("Storage unavailable")
            return replace(src, dest)

        with patch.object(Path, "replace", fail), self.assertRaises(OSError):
            self.install()
        self.assertTrue((self.app / ".batoplex-update").exists())
        (self.src / "fonts/regular.ttf").unlink()
        with self.assertRaises(OSError):
            self.install()
        self.assertEqual(self.snapshot(), before)

    def test_reject_linked_directory(self):
        self.app.symlink_to(self.src, target_is_directory=True)
        with self.assertRaises(ValueError):
            self.install()

    def test_upgrade_from_legacy_marker(self):
        self.install()
        (self.app / "INSTALLED").write_text(installer.marker(self.app, self.ports))
        (self.app / "installer.py").unlink()
        self.install()
        self.assertTrue((self.app / "installer.py").exists())
