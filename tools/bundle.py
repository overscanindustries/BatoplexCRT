"""Package only the files listed in the release manifest."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"


def sources(native=False):
    files = {}
    for line in (ROOT / "tools/bundle-files.txt").read_text().splitlines():
        if line.startswith("native/") and not native:
            continue
        source, _, dest = line.partition(" -> ")
        dest = dest or source
        path = ROOT / source
        if (not path.is_file() or path.resolve() != path or not path.is_relative_to(ROOT)
                or Path(dest).is_absolute() or ".." in Path(dest).parts or dest in files):
            raise ValueError("Invalid release file: " + line)
        files[dest] = path
    return files


def verify(archive, folder, names):
    expected = {folder + "/" + name for name in names}
    with tarfile.open(archive) as bundle:
        for item in bundle:
            if not item.isfile() or item.name not in expected:
                raise ValueError("Unexpected archive entry: " + item.name)
            expected.remove(item.name)
    if expected:
        raise ValueError("Missing release files: " + str(sorted(expected)))


def build():
    native = os.environ.get("BATOPLEX_WITH_NATIVE") == "1" and os.environ.get("BATOPLEX_NO_NATIVE") != "1"
    files = sources(native)
    version = re.search(r'^VERSION = "([0-9]+\.[0-9]+\.[0-9]+)"$',
                        files["batoplex/config.py"].read_text(), re.M)[1]
    folder = "batoplex-" + version
    DIST.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=DIST) as work:
        archive = Path(work) / (folder + ".tar.gz")
        files["VERSION"] = Path(work) / "VERSION"
        files["VERSION"].write_text(version + "\n")
        # Check every installed file again after extraction and staging on Batocera.
        payload = {name: hashlib.sha256(path.read_bytes()).hexdigest()
                   for name, path in files.items() if name not in {"install.sh", "INSTALL.md", "probe.sh"}}
        files["FILES"] = Path(work) / "FILES"
        files["FILES"].write_text(json.dumps(payload))
        with tarfile.open(archive, "w:gz") as bundle:
            for name, path in sorted(files.items()):
                info = tarfile.TarInfo(folder + "/" + name)
                info.size = path.stat().st_size
                info.mode = 0o755 if name.endswith(".sh") or name == "native/bpx-milkdrop" else 0o644
                with path.open("rb") as src:
                    bundle.addfile(info, src)
        verify(archive, folder, files)
        if native:
            shutil.copyfile(ROOT / "native/.cache/projectm-4.1.8-src.tar.gz",
                            DIST / "projectm-4.1.8-src.tar.gz")
        checksum = hashlib.sha256(archive.read_bytes()).hexdigest() + "  " + archive.name
        archive.replace(DIST / archive.name)
        (DIST / (archive.name + ".sha256")).write_text(checksum + "\n")
        print(checksum)


if __name__ == "__main__":
    build()
