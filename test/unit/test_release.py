import io
from pathlib import Path
import tarfile
import tempfile
import unittest
import xml.etree.ElementTree as ET

from batoplex import log
from launcher import ports_art
from tools import bundle


class TestPortsArtwork(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.app = Path(d.name)
        self.ports = self.app / "ports"
        self.ports.mkdir()
        self.xml = self.ports / "gamelist.xml"
        (self.app / "art").mkdir()
        for kind in ("cover", "logo"):
            (self.app / "art" / ("batoplex-" + kind + ".png")).write_bytes(kind.encode())

    def test_update_and_restore(self):
        self.xml.write_text('<gameList><!--keep--><game><path>./Other.sh</path></game>'
                            '<game><path>Batoplex.sh</path><favorite>true</favorite>'
                            '<image>./mine.png</image></game></gameList>')
        for _ in range(2):
            ports_art.update(self.app, self.ports)
        root = ET.parse(self.xml).getroot()
        self.assertEqual(len(root), 2)
        self.assertEqual(root[1].findtext("marquee"), "./images/BatoplexCRT-logo.png")
        self.assertEqual(root[1].findtext("thumbnail"), "./images/BatoplexCRT-icon.png")
        self.assertEqual(root[1].findtext("image"), root[1].findtext("thumbnail"))
        self.assertEqual((self.ports / root[1].findtext("thumbnail")).read_bytes(), b"cover")
        ports_art.update(self.app, self.ports, remove=True)
        self.assertIn("<!--keep-->", self.xml.read_text())
        restored = ET.parse(self.xml).getroot()[1]
        self.assertEqual(restored.findtext("image"), "./mine.png")
        self.assertEqual(restored.findtext("favorite"), "true")
        self.assertIsNone(restored.find("marquee"))

    def test_bad_list_unchanged(self):
        self.xml.write_text("<gameList>")
        with self.assertRaises(ET.ParseError):
            ports_art.update(self.app, self.ports)
        self.assertEqual(self.xml.read_text(), "<gameList>")

    def test_created_entry_uses_batoplexcrt_name(self):
        ports_art.update(self.app, self.ports)
        root = ET.parse(self.xml).getroot()
        self.assertEqual(root[0].findtext("name"), "BatoplexCRT")
        ports_art.update(self.app, self.ports, remove=True)
        self.assertEqual(len(ET.parse(self.xml).getroot()), 0)

    def test_user_change_survives_removal(self):
        ports_art.update(self.app, self.ports)
        self.xml.write_text(self.xml.read_text().replace("./images/BatoplexCRT-logo.png", "./custom.png"))
        ports_art.update(self.app, self.ports, remove=True)
        self.assertIn("./custom.png", self.xml.read_text())


class TestBundle(unittest.TestCase):
    def test_standard_bundle(self):
        files = bundle.sources()
        self.assertIn("ports_art.py", files)
        self.assertIn("art/batoplex-cover.png", files)
        self.assertIn("art/batoplex-icon.png", files)
        self.assertIn("batoplex/savers/planted.py", files)
        self.assertNotIn("batoplex/airplay.py", files)
        self.assertFalse(any(n.startswith("native/") or n.endswith((".json", ".log", ".pem")) for n in files))

    def test_native_preset_manifest(self):
        manifest = (bundle.ROOT / "tools/bundle-files.txt").read_text().splitlines()
        presets = [name for name in manifest if name.endswith(".milk")]
        self.assertEqual(len(set(presets)), 12)
        for name in presets:
            self.assertEqual(Path(name).parent, Path("native/presets"))
            self.assertIn(b"[preset00]", (bundle.ROOT / name).read_bytes(), name)

    def test_unexpected_file_and_symlink(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bundle.tar.gz"
            for name, kind in (("auth.json", tarfile.REGTYPE), ("VERSION", tarfile.SYMTYPE)):
                with tarfile.open(path, "w:gz") as archive:
                    info = tarfile.TarInfo("test/" + name)
                    info.type = kind
                    archive.addfile(info, io.BytesIO())
                with self.assertRaises(ValueError):
                    bundle.verify(path, "test", {"VERSION"})

    def test_redaction(self):
        text = log.redact("https://home.example/video?pin=0000 /switch?pin=1111 X-Plex-Token=example")
        for value in ("home.example", "0000", "1111", "example"):
            self.assertNotIn(value, text)
