"""Forward one authenticated Batoplex stereo stream to a dedicated OwnTone server."""
import hmac
import json
import os
import select
import socketserver
import ssl
import threading
import time
import urllib.request
from pathlib import Path

HOST = os.environ["OWNTONE_HOST"]
CLIENT = os.environ["BATOPLEX_HOST"]
TOKEN = Path("/private/token").read_text().strip()
if not TOKEN:
    raise ValueError("The bridge token is empty")
TLS = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
TLS.load_cert_chain("/private/cert", "/private/key")
LOCK = threading.Lock()


def api(path, data=None):
    req = urllib.request.Request("http://%s:3689/api/" % HOST + path)
    if data is not None:
        req.method = "PUT"
        req.add_header("Content-Type", "application/json")
        req.data = json.dumps(data).encode()
    with urllib.request.urlopen(req, timeout=5) as response:
        return json.loads(response.read() or b"{}")


def rooms():
    return {o["id"]: o for o in api("outputs")["outputs"] if o["type"].startswith("AirPlay")}


def update(selected):
    if not selected or not selected.keys() <= rooms().keys():
        raise ValueError("Unknown output")
    for key, volume in selected.items():
        api("outputs/" + key, {"volume": max(0, min(100, int(volume)))})


def prime(pipe):
    # Trigger connection setup with 80 ms of silence. OwnTone reports "pause"
    # while its output clock runs and fills the initial playback buffer.
    for _ in range(4):
        if not select.select([], [pipe], [], 1)[1] or pipe.write(bytes(3528)) != 3528:
            raise OSError("Cannot prime audio input")
    deadline = time.monotonic() + 4
    while api("player")["state"] == "stop":
        if time.monotonic() >= deadline:
            raise TimeoutError("Speaker connection timeout")
        time.sleep(.01)


def stream(conn, source, selected):
    with LOCK:
        if not selected or not selected.keys() <= rooms().keys():
            return
        try:
            api("outputs/set", {"outputs": list(selected)})
            update(selected)
            active = {k for k, v in rooms().items() if v["selected"]}
            if active != selected.keys():
                return
            fd = os.open("/media/Batoplex", os.O_WRONLY | os.O_NONBLOCK)
            with os.fdopen(fd, "wb", buffering=0) as pipe:
                prime(pipe)
                conn.sendall(b"true\n")
                frames = 0
                while block := source.read(1764):
                    frames += 1
                    if frames % 400 == 0:
                        active = {k for k, v in rooms().items() if v["selected"]}
                        if active != selected.keys() or api("player")["state"] != "play":
                            break
                    if not select.select([], [pipe], [], 3)[1] or pipe.write(block) != len(block):
                        break
        finally:
            try:
                api("player/stop", {})
            finally:
                api("outputs/set", {"outputs": []})


class Handler(socketserver.BaseRequestHandler):
    def handle(self):
        if self.client_address[0] != CLIENT:
            return
        self.request.settimeout(5)
        try:
            with TLS.wrap_socket(self.request, server_side=True) as conn, conn.makefile("rb") as src:
                req = json.loads(src.readline(4096))
                if not hmac.compare_digest(req.get("token", ""), TOKEN):
                    return
                if "play" in req:
                    stream(conn, src, req["play"])
                elif "level" in req:
                    update(req["level"])
                    conn.sendall(b"true\n")
                else:
                    conn.sendall(json.dumps({k: v["name"] for k, v in rooms().items()}).encode() + b"\n")
        except (OSError, ValueError) as error:
            print(type(error).__name__, str(error)[:100])


socketserver.ThreadingTCPServer.allow_reuse_address = True
with socketserver.ThreadingTCPServer((HOST, 13689), Handler) as server:
    server.serve_forever()
