"""Optional AirPlay output. Only capture the current Batoplex mpv process."""
from contextlib import contextmanager
import json
import os
import select
import socket
import ssl
import subprocess
import threading
import time

from . import config, inputs, log

L = log.get("airplay")


def connect(settings, **request):
    host = settings["host"]
    ctx = ssl.create_default_context(cadata=settings["cert"])
    with socket.create_connection((host, 13689), timeout=5) as raw:
        conn = ctx.wrap_socket(raw, server_hostname=host)
    try:
        conn.sendall(json.dumps(dict(request, token=settings["token"])).encode() + b"\n")
        with conn.makefile("rb") as reply:
            return conn, json.loads(reply.readline(65536))
    except Exception:
        conn.close()
        raise


def stream_id(pid):
    data = subprocess.check_output(["pw-dump"], timeout=3)
    props = {o["id"]: o.get("info", {}).get("props", {}) for o in json.loads(data)}
    for p in props.values():
        client = props.get(p.get("client.id"), {})
        if p.get("media.class") == "Stream/Output/Audio" and str(
                client.get("application.process.id")) == str(pid):
            return int(p["object.serial"])
    return None


# Keep the original sink for games, menu sounds and the visualizer. Only this
# mpv stream moves. The capture point is upstream of the local delay.
ROUTE_LOCK = threading.Lock()


def pactl(*args):
    return subprocess.check_output(["pactl", *args], text=True, timeout=2).strip()


def audio_nodes(kind):
    return {row[0]: row[1] for row in (line.split() for line in
            pactl("list", "short", kind).splitlines()) if len(row) > 1}


@contextmanager
def local_route(index, delay_ms):
    index = str(index)
    sink_id = audio_nodes("sink-inputs")[index]
    target = audio_nodes("sinks")[sink_id]
    if not delay_ms:
        yield target, None
        return
    name = "batoplex_sync_" + index

    def move(destination):
        nodes = json.loads(subprocess.check_output(["pw-dump"], timeout=2))
        by_serial = {str(n.get("info", {}).get("props", {}).get("object.serial")): n["id"]
                     for n in nodes if n["type"].endswith(":Node")}
        serial = {v: k for k, v in audio_nodes("sinks").items()}[destination]
        try:
            subprocess.check_output(["pw-metadata", "-n", "default", str(by_serial[index]),
                                     "target.object", serial, "Spa:Id"], timeout=2)
        except (FileNotFoundError, subprocess.CalledProcessError):
            pactl("move-sink-input", index, destination)

    cmd = ["pw-loopback", "-n", name, "-d", str(delay_ms / 1000), "-P", target,
           "--capture-props=media.class=Audio/Sink node.name=" + name +
           " node.virtual=true priority.session=1",
           "--playback-props=node.dont-reconnect=true"]
    with subprocess.Popen(cmd) as loop:
        moved = False
        try:
            for _ in range(40):
                if loop.poll() is not None:
                    raise RuntimeError("Local delay unavailable")
                if name in audio_nodes("sinks").values():
                    break
                time.sleep(.025)
            else:
                raise RuntimeError("Local output timeout")
            # WirePlumber publishes the sink before it has linked its ports.
            time.sleep(.10)
            move(name)
            moved = True
            for attempt in range(40):
                current = audio_nodes("sink-inputs").get(index)
                if audio_nodes("sinks").get(current) == name:
                    break
                if attempt in (6, 18, 30):
                    move(target)
                    time.sleep(.05)
                    move(name)
                time.sleep(.025)
            else:
                raise RuntimeError("Cannot move audio stream")
            yield name, loop
        finally:
            try:
                if moved and index in audio_nodes("sink-inputs"):
                    move(target)
            finally:
                loop.terminate()
                try:
                    loop.wait(timeout=.5)
                except subprocess.TimeoutExpired:
                    loop.kill()


def send(settings, pid, selected, stop, delay_ms):
    for _ in range(30):
        if stop.is_set():
            return
        index = stream_id(pid)
        if index is not None:
            break
        stop.wait(.1)
    else:
        raise RuntimeError("No mpv stream")
    with local_route(index, delay_ms) as (sink, loop):
        if stop.is_set():
            return
        conn, ready = connect(settings, play=selected)
        with conn:
            if not ready or stop.is_set():
                return
            conn.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            cmd = ["parec", "-d", sink + ".monitor", "--monitor-stream=%d" % index,
                   "--latency-msec=10", "--format=s16le", "--rate=44100",
                   "--channels=2", "--raw"]
            with subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:
                try:
                    while not stop.is_set():
                        if loop is not None and loop.poll() is not None:
                            break
                        if select.select([proc.stdout], [], [], .05)[0]:
                            block = os.read(proc.stdout.fileno(), 3528)
                            if not block:
                                break
                            conn.sendall(block)
                finally:
                    proc.kill()


class AirPlay:
    def __init__(self, app):
        self.app = app
        self.rooms = {}
        self.selected = {}
        self.status = "Find speakers"
        self.job = None
        self.stop = threading.Event()
        self.level_at = None
        self.level_pending = False
        self.delay = .55
        self.local_ms = 550
        self.timing_path = os.path.join(config.data_dir(), "airplay-timing.json")
        try:
            with open(self.timing_path) as f:
                timing = json.load(f)
            self.local_ms = max(0, min(3000, int(timing["local_ms"])))
            self.delay = max(0, min(5, float(timing["video"])))
        except (OSError, KeyError, ValueError, TypeError, OverflowError):
            pass
        self.delayed = None
        self.settings = None
        try:
            with open(os.path.join(config.data_dir(), "airplay.json")) as f:
                data = json.load(f)
                if isinstance(data, dict) and all(isinstance(data.get(k), str) and data[k].strip()
                                                  for k in ("host", "cert", "token")):
                    self.settings = data
        except (OSError, ValueError):
            pass

    def discover(self, done):
        self.status = "Finding speakers..."
        def worker():
            try:
                conn, rooms = connect(self.settings)
                conn.close()
            except (OSError, ValueError, KeyError):
                rooms = {}
            def finish():
                self.rooms = rooms
                self.status = "Refresh" if rooms else "No speakers. Retry"
                done()
            self.app.post(finish)
        threading.Thread(target=worker, daemon=True).start()

    def summary(self):
        if not self.selected:
            return ""
        names = [self.rooms.get(k, k) for k in self.selected]
        return names[0] if len(names) == 1 else "%d speakers" % len(names)

    def rows(self, video=False):
        rows = [("off", "Local only")]
        if video:
            rows.append(("delay", "Picture Sync: %d ms" % round(self.delay * 1000)))
        for key, name in self.rooms.items():
            level = "%d%%" % self.selected[key] if key in self.selected else "Off"
            rows.append((key, "%s  %s" % (name, level)))
        rows.append(("sync", "TV Speaker Sync: %d ms" % self.local_ms))
        return rows + [("refresh", self.status)]

    def change(self, key, action):
        step = -1 if action == inputs.LEFT else 1
        if key in ("delay", "sync"):
            if action == inputs.OK:
                return
            if key == "sync":
                self.local_ms = max(0, min(3000, self.local_ms + 10 * step))
            else:
                self.delay = max(0, min(5, round(self.delay + step * .05, 2)))
            try:
                config.atomic_write(self.timing_path, json.dumps(
                    {"local_ms": self.local_ms, "video": self.delay}), mode=0o600)
            except OSError:
                self.app.toast("Can't save AirPlay timing")
        elif key == "off":
            self.selected.clear()
        elif key in self.rooms:
            if action == inputs.OK:
                if key in self.selected:
                    del self.selected[key]
                else:
                    self.selected[key] = 15
            elif key in self.selected:
                self.selected[key] = max(0, min(100, self.selected[key] + step * 5))
                self.level_at = time.monotonic() + .25
            elif action == inputs.RIGHT:
                self.selected[key] = 15

    def open_music(self):
        from .screens.menu import MenuScreen
        output = self

        class RoomMenu(MenuScreen):
            def row_labels(self):
                return [label for _, label in self.rows]

            def refresh(self):
                cur_k = self.rows[self.focus][0] if self.rows else None
                self.rows = output.rows()
                keys = [r[0] for r in self.rows]
                self.focus = keys.index(cur_k) if cur_k in keys else min(self.focus, len(self.rows) - 1)
                self._sync_top()

            def handle(self, a):
                if a not in (inputs.OK, inputs.LEFT, inputs.RIGHT):
                    return super().handle(a)
                key = self.rows[self.focus][0]
                if key == "refresh":
                    output.discover(self.refresh)
                else:
                    output.change(key, a)
                self.refresh()

        panel = RoomMenu(self.app, self.app.top, "AirPlay", self.rows())
        self.app.overlay(panel)
        self.discover(panel.refresh)
        panel.refresh()

    def open_video(self, player):
        prev = player.pmenu if isinstance(player.pmenu, dict) and player.pmenu.get("title") == "AirPlay" else None
        menu = prev or {"title": "AirPlay", "focus": 0, "rows": []}
        player.pmenu = menu
        def refresh():
            cur_k = menu["rows"][menu["focus"]][0] if menu["rows"] and menu["focus"] < len(menu["rows"]) else None
            menu["rows"] = self.rows(True)
            keys = [r[0] for r in menu["rows"]]
            menu["focus"] = keys.index(cur_k) if cur_k in keys else min(menu["focus"], len(menu["rows"]) - 1)
        self.discover(refresh)
        refresh()

    def close(self):
        self.stop.set()
        self.selected.clear()

    def _volume(self):
        if self.level_pending or self.level_at is None or time.monotonic() < self.level_at:
            return
        self.level_pending = True
        self.level_at = None
        levels = self.selected.copy()

        def finish(ok):
            self.level_pending = False
            if not ok:
                self.app.toast("Cannot set AirPlay volume.")

        def worker():
            try:
                conn, _ = connect(self.settings, level=levels)
                conn.close()
            except (OSError, ValueError, KeyError):
                self.app.post(lambda: finish(False))
            else:
                self.app.post(lambda: finish(True))
        threading.Thread(target=worker, daemon=True).start()

    def tick(self):
        if not self.settings:
            return
        app = self.app
        player = app.playback
        if not app.playing and not app.music.active:
            self.selected.clear()
        movie = getattr(player.s, "mpv", None) if app.playing else None
        music = app.audio.m if app.music.state == "playing" and app.audio.owner == "music" else None
        m = movie if app.playing else music
        proc = getattr(m, "proc", None)
        target = (movie, self.delay) if movie and self.selected else None
        if target != self.delayed:
            if self.delayed and self.delayed[0] is movie:
                movie.set("audio-delay", 0)
            if target:
                movie.set("audio-delay", -self.delay)
            self.delayed = target
        if not proc or not self.selected or (movie and (player.paused or player.session != "playing")):
            self.stop.set()
            self.job = None
            return
        key = (proc.pid, tuple(self.selected), self.local_ms)
        if key == self.job:
            self._volume()
            return
        prev_job = self.job
        self.stop.set()
        self.level_at = None
        self.job = key
        stop = self.stop = threading.Event()
        selected = self.selected.copy()

        def ended():
            if stop.is_set():
                return
            self.job = None
            self.selected.clear()
            app.toast("AirPlay stopped. Check speakers.")

        def worker():
            if stop.wait(.60 if prev_job and prev_job[:2] == key[:2] else .12):
                return
            try:
                with ROUTE_LOCK:
                    send(self.settings, proc.pid, selected, stop, key[2])
            except (OSError, ValueError, KeyError, RuntimeError, subprocess.SubprocessError) as e:
                L.info("AirPlay stopped: %s", e)
            finally:
                app.post(ended)
        # Let the worker restore the sink and reap pw-loopback at exit.
        threading.Thread(target=worker, daemon=False).start()
