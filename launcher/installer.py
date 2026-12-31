"""Stage the release on each destination disk. Replace only files this installation owns."""
import hashlib
import json
import platform
import re
import shutil
import signal
import sys
import tempfile
from contextlib import ExitStack
from pathlib import Path
from xml.etree.ElementTree import ParseError

if __package__:
    from . import ports_art
else:
    import ports_art

LAUNCHERS = ("launcher/Batoplex.sh", "launcher/Batoplex.sh.keys")
ROOT_FILES = {"VERSION", "LICENSE", "installer.py", "ports_art.py", "uninstall.sh"}


def destination(app, ports, name):
    path = Path(name)
    if name in LAUNCHERS:
        return ports / path.name
    if name not in ROOT_FILES and (len(path.parts) < 2 or ".." in path.parts or
                                   path.parts[0] not in {"batoplex", "fonts", "art", "native", "sounds"}):
        raise ValueError("Invalid installation path: " + name)
    return app / path


def check_path(path):
    if path.resolve() != path or path.is_symlink():
        raise ValueError("Refusing linked path: " + str(path))


def marker(app, ports):
    # The first three lines identify releases from before the file list.
    return "".join(str(path) + "\n" for path in (app, *(ports / Path(n).name for n in LAUNCHERS)))


def owned(app, ports, incoming=None):
    if (app / ".batoplex-update").exists():
        raise ValueError("Run install.sh again to recover the interrupted update.")
    record = app / "INSTALLED"
    for path in (app, ports, record, app / "data", app / "data/visualizer"):
        check_path(path)
    if incoming and not record.exists() and (not app.exists() or not any(app.iterdir())):
        return set()
    header = marker(app, ports)
    text = record.read_text() if record.is_file() else ""
    if not text.startswith(header):
        raise ValueError("Unrecognized Batoplex directory. Check " + str(app))
    if text == header and incoming and (app / "uninstall.sh").is_file():
        # Legacy installations have no file list. Do not claim any additional files.
        return set(incoming) - {"installer.py"}
    names = json.loads(text[len(header):])
    if not isinstance(names, list) or not all(isinstance(n, str) for n in names):
        raise ValueError("Invalid installation record")
    for name in names:
        destination(app, ports, name)
    return set(names)


def check_launcher(path):
    data = path.read_bytes()
    return b"BATOPLEX-LAUNCHER" in data or b"Close playback, then exit Batoplex" in data


def remove_empty(folder):
    if folder.is_dir() and not any(folder.iterdir()):
        folder.rmdir()


def recover(app, ports):
    """Restore a failed commit. A second interruption can resume the same recovery."""
    journal = app / ".batoplex-update"
    check_path(journal)
    if not journal.exists():
        return
    plan = json.loads(journal.read_text())
    if (not isinstance(plan, dict) or plan.get("app") != str(app) or plan.get("ports") != str(ports)
            or len(plan.get("work", [])) != 2 or not plan.get("files")):
        raise ValueError("Unrecognized update record")
    work = []
    for root, name in zip((app, ports), plan["work"]):
        if not re.fullmatch(r"\.batoplex-[a-z0-9_]+", name):
            raise ValueError("Invalid update directory")
        folder = root / name
        check_path(folder)
        if not folder.is_dir():
            raise ValueError("Missing update directory: " + str(folder))
        work.append(folder)
    extra = {app / "ports-art.json", app / "INSTALLED", ports / "gamelist.xml"}
    extra.update(ports / "images" / n for n in ports_art.FILENAMES.values())
    for index in reversed(range(len(plan["files"]))):
        filename, had_old, digest = plan["files"][index]
        path = Path(filename)
        check_path(path)
        if path not in extra:
            name = str(path.relative_to(app)) if path.is_relative_to(app) else "launcher/" + path.name
            if destination(app, ports, name) != path:
                raise ValueError("Invalid recovery path")
        staged = work[0 if path.is_relative_to(app) else 1] / str(index)
        backup = staged.with_suffix(".old")
        check_path(backup)
        restore = backup.exists()
        discard = not had_old and not staged.exists() and path.exists()
        if (restore or discard) and path.exists():
            if not digest or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
                raise ValueError("File changed during recovery: " + str(path))
        if restore:
            backup.replace(path)
        elif discard:
            path.unlink()
    if not (app / "INSTALLED").exists():
        # A first install created the staging directories. Authorize a retry in this directory.
        ports_art.atomic_write(str(app / "INSTALLED"), marker(app, ports) + "[]", mode=0o600)
    journal.unlink()
    for folder in work:
        for file in folder.iterdir():
            if file.name.isdecimal() and file.is_file():
                file.unlink()
        remove_empty(folder)


def commit(app, ports, work, changes):
    # A durable record precedes the first rename. Keep it and the backups if recovery fails.
    journal = app / ".batoplex-update"
    plan = {"app": str(app), "ports": str(ports), "work": [d.name for d in work],
            "files": [(str(path), path.exists(), digest) for path, _, digest in changes]}
    ports_art.atomic_write(str(journal), json.dumps(plan), mode=0o600)
    try:
        for path, staged, digest in changes:
            if path.exists():
                path.replace(staged.with_suffix(".old"))
            if digest:
                staged.replace(path)
        journal.unlink()
    except BaseException:
        recover(app, ports)
        raise


def install(source, app, ports):
    files = json.loads((source / "FILES").read_text())
    if not isinstance(files, dict) or not ROOT_FILES.union(LAUNCHERS, {"batoplex/__main__.py"}) <= files.keys():
        raise ValueError("Invalid release file list")
    check_path(app)
    check_path(ports)
    recover(app, ports)
    previous = owned(app, ports, files)
    if platform.machine() != "x86_64":
        files.pop("native/bpx-milkdrop", None)
    with ExitStack() as created:
        def directory(path, mode=0o755):
            if not path.exists():
                directory(path.parent)
                path.mkdir(mode=mode)
                created.callback(remove_empty, path)

        directory(app)
        directory(ports)
        stage_release(source, app, ports, files, previous, directory)
        created.pop_all()


def stage_release(source, app, ports, files, previous, directory):
    changes = []

    def cleanup(folder):
        if not (app / ".batoplex-update").exists() and folder.exists():
            shutil.rmtree(folder)

    with ExitStack() as staging:
        work = []
        for root in (app, ports):
            folder = Path(tempfile.mkdtemp(dir=root, prefix=".batoplex-"))
            staging.callback(cleanup, folder)
            work.append(folder)

        def stage(filename, data, mode=None):
            path = Path(filename)
            check_path(path)
            directory(path.parent)
            if path.exists() and not path.is_file():
                raise ValueError("Expected a regular file: " + str(path))
            tmp = work[0 if path.is_relative_to(app) else 1] / str(len(changes))
            digest = None
            if data is not None:
                mode = mode or (path.stat().st_mode & 0o777 if path.exists() else 0o644)
                ports_art.atomic_write(str(tmp), data, mode=mode)
                digest = hashlib.sha256(tmp.read_bytes()).hexdigest()
            changes.append((path, tmp, digest))
            return digest

        for name, digest in files.items():
            path = destination(app, ports, name)
            check_path(path)
            if path.exists() and (name not in previous or
                                  (name in LAUNCHERS and (not path.is_file() or not check_launcher(path)))):
                raise ValueError("Refusing to overwrite " + str(path))
            src = source / name
            check_path(src)
            mode = 0o755 if name.endswith(".sh") or name == "native/bpx-milkdrop" else 0o644
            if stage(path, src.read_bytes(), mode) != digest:
                raise ValueError("Invalid release file: " + name)
        for name in previous - files.keys():
            stage(destination(app, ports, name), None)
        ports_art.update(app, ports, source=source, write=stage)
        stage(app / "INSTALLED", marker(app, ports) + json.dumps(sorted(files)), 0o600)
        directory(app / "data", 0o700)
        (app / "data").chmod(0o700)
        directory(app / "data/visualizer")
        commit(app, ports, work, changes)


def remove(app, ports, keep):
    names = owned(app, ports)
    ports_art.update(app, ports, remove=True)
    dirs = set()
    for name in names:
        path = destination(app, ports, name)
        if path.is_symlink() or path.resolve() != path or not path.is_file():
            continue
        if name in LAUNCHERS and not check_launcher(path):
            continue
        path.unlink()
        if path.suffix == ".py":
            cache = path.parent / "__pycache__"
            if cache.is_dir() and not cache.is_symlink():
                for pyc in cache.glob(path.stem + ".cpython-*.pyc"):
                    pyc.unlink()
                dirs.add(cache)
        if path.is_relative_to(app):
            dirs.update(parent for parent in path.parents if parent != app and parent.is_relative_to(app))
    for folder in sorted(dirs, reverse=True):
        remove_empty(folder)
    if keep:
        ports_art.atomic_write(str(app / "INSTALLED"), marker(app, ports) + "[]", mode=0o600)
        print("Removed the app. Kept", app / "data")
    else:
        if (app / "data").is_dir():
            shutil.rmtree(app / "data")
        (app / "INSTALLED").unlink()
        if not any(app.iterdir()):
            app.rmdir()
        else:
            print("Kept additional files in", app)


if __name__ == "__main__":
    app, ports = ports_art.APP, ports_art.PORTS
    try:
        if sys.argv[1:] == ["install"]:
            signal.signal(signal.SIGTERM, signal.default_int_handler)
            signal.signal(signal.SIGHUP, signal.default_int_handler)
            install(Path(__file__).resolve().parent, app, ports)
        elif sys.argv[1:] == ["check"]:
            owned(app, ports)
        elif sys.argv[1:] in (["remove", "0"], ["remove", "1"]):
            remove(app, ports, sys.argv[2] == "1")
        else:
            sys.exit("Use install.sh or uninstall.sh.")
    except (OSError, ValueError, ParseError) as error:
        sys.exit("Cannot update Batoplex: " + str(error))
