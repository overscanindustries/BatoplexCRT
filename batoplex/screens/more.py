"""More groups libraries by server. Other Sources lists the available special pins.
Manage contains setup actions. A opens the selection. X changes its pin.
"""
from types import SimpleNamespace

from .. import draw, inputs, radio
from ..config import (LIVE_ENTRY, LIVE_PIN, WATCH_ENTRY, WATCH_PIN, RADIO_ENTRY, RADIO_PIN,
                      PLAYLIST_ENTRY, PLAYLIST_PIN)
from . import Screen, listlayout


class MoreScreen(Screen):
    name = "MORE"
    menu_title = "MORE"

    def __init__(self, app):
        super().__init__(app)
        self.focus = 0
        self.top = 0
        self.libs = {}            # server id -> [library Item], or None while it loads
        self.focus_key = None     # the focused library, kept when groups above it load
        self.moved = False        # the user moved the focus: no more first-library pick
        self._load()

    def sources_changed(self):
        """A server connected while More is open: load its libraries."""
        self._load()

    # ---------------------------------------------------------------- data
    def _servers(self):
        """[(server id, name, owned, provider or None)] in Sources order, then the servers of
        the account that are not connected."""
        src = self.app.sources
        out = []
        for sid in src.order:
            p = src.providers.get(sid)
            name = getattr(p, "server_name", "")
            if not name and sid == src.home_id:
                name = self.app.secrets.get("server_name") or ""
            name = name or "Server"
            owned = bool(getattr(p, "owned", True))
            out.append((sid, name, owned, p))
        known = set(src.order) | {getattr(p, "server_id", None) for p in src.providers.values()}
        for sid, srv in sorted((self.app.secrets.v.get("servers") or {}).items(),
                               key=lambda kv: (kv[1] or {}).get("name") or ""):
            if sid not in known and sid != "legacy":   # "legacy": the home server, old file
                out.append((sid, (srv or {}).get("name") or "Server", bool((srv or {}).get("owned")),
                            None))
        return out

    def _load(self):
        """Loaded sections are used at once; a server without them loads on a worker. Servers
        already listed or loading are left alone."""
        for sid, _n, _o, p in self._servers():
            if p is None or not hasattr(p, "libraries") or sid in self.libs:
                continue
            try:
                libs = p.libraries(cached=True)
            except Exception:
                libs = None
            if libs is not None:
                self.libs[sid] = libs
                continue
            self.libs[sid] = None
            p.sections_busy = True                   # the panel does not load them again

            def done(libs, sid=sid, p=p):
                p.sections_busy = False
                self.libs[sid] = libs or []
                self._tell_others()

            def fail(_e, sid=sid, p=p):
                p.sections_busy = False
                self.libs.pop(sid, None)             # unavailable; the next connect tries again
            self.run_bg(p.libraries, done, fail)

    def _tell_others(self):
        """Sections arrived: a side panel on the stack shows those pins as available now."""
        for scr in list(self.app.stack):
            if scr is not self and hasattr(scr, "sources_changed"):
                scr.sources_changed()

    def rows(self):
        """Server groups come first. Other Sources lists available pins. Manage holds setup actions."""
        pins = {(e["server"], e["section"]) for e in self._entries()}
        local = self.app.sources.local_images
        out = []
        for sid, name, owned, _p in self._servers():
            out.append(("head", sid, name if owned else "%s • Shared" % name, ""))
            libs = self.libs.get(sid, "down")
            if libs == "down":
                out.append(("text", ("server", sid), "Server offline", ""))
            elif libs is None:
                out.append(("text", ("server", sid), "Loading…", ""))
            elif not libs:
                out.append(("text", ("server", sid), "No libraries", ""))
            else:
                for l in libs:
                    on = local or (l.server_id, l.section_id) in pins
                    out.append(("lib", l, l.title, "Pinned" if on else ""))
        if local:                               # no server: no network request
            return out
        groups = []
        sources = []
        if getattr(self.app, "watch_visible", bool)():
            on = (WATCH_PIN, WATCH_ENTRY["section"]) in pins
            sources.append(("watchpin", "watchlist", "Watchlist", "Pinned" if on else ""))
        lu = getattr(self.app, "lineup", None)
        n = lu.count() if lu is not None else 0     # Channels, opt-in
        if n:
            on = (LIVE_PIN, LIVE_ENTRY["section"]) in pins
            sources.append(("livepin", "livetv", "Channels", "Pinned" if on else ""))
        if self.app.sources.has_playlists():
            on = (PLAYLIST_PIN, PLAYLIST_ENTRY["section"]) in pins
            sources.append(("playlistpin", "playlists", "Playlists", "Pinned" if on else ""))
        if radio.stations():
            on = (RADIO_PIN, RADIO_ENTRY["section"]) in pins
            sources.append(("radiopin", "radio", "Radio", "Pinned" if on else ""))
        if sources:
            groups.append([("head", "other_sources", "Other Sources", "")] + sources)
        groups.append([("head", "manage", "Channels & Radio", ""),
                       ("live", "channels" if n else "livetv_setup",
                        "Manage Channels" if n else "Set Up Channels", ""),
                       ("add", "add_stations", "Add Radio Stations", "")])
        for g in groups:
            out += ([("gap", ("gap", len(out)), "", "")] if out else []) + g
        if len(self._servers()) > 1:
            out += [("gap", ("gap", len(out)), "", ""),
                    ("text", "pin-note",
                     "Pin a library from a server to include it in Home and Search", "")]
        return out

    def _focused(self):
        r = self._focused_row()
        return r[1] if r is not None and r[0] == "lib" else None

    def _pin_target(self):
        """Return the library or the equivalent pin fields for another source."""
        r = self._focused_row()
        if r is not None:
            if r[0] == "lib":
                return r[1]
            if r[0] in ("livepin", "watchpin", "radiopin", "playlistpin"):
                return SimpleNamespace(server_id=r[1], section_id=0, title=r[2])
        return None

    def _focused_row(self):
        its = listlayout.items(self.rows())
        if not its:
            return None
        if not self.moved:              # Open on the first library, else an action
            first = next((r for r in its if r[0] == "lib"), None) or \
                next((r for r in its if r[0] in ("watchpin", "livepin", "radiopin",
                                                 "playlistpin", "live", "add")), None)
            if first is not None:
                self.focus_key = self._key(first)
        if self.focus_key is not None:               # rows above may have changed
            k = next((i for i, r in enumerate(its) if self._key(r) == self.focus_key), None)
            if k is not None:
                self.focus = k
        self.focus = max(0, min(self.focus, len(its) - 1))
        return its[self.focus]

    def _set_focus(self, i):
        self.moved = True
        its = listlayout.items(self.rows())
        self.focus = max(0, min(len(its) - 1, i))
        r = its[self.focus] if its else None
        self.focus_key = self._key(r) if r else None

    @staticmethod
    def _key(r):
        """A row's identity: (server, section) for a library, ("server", id) for a status row."""
        return (r[1].server_id, r[1].section_id) if r[0] == "lib" else r[1]

    # ---------------------------------------------------------------- pins
    def _entries(self):
        st = self.app.settings
        if not st.seeded():
            self.app.sources.pinned(st)              # seed the defaults first
        return st.pin_entries()

    def toggle_pin(self, lib):
        from .actions import toggle_pin
        toggle_pin(self.app, (lib.server_id, lib.section_id), lib.title)

    def refresh_servers(self):
        self.libs.clear()
        self._load()
        if hasattr(self.app, "toast"):
            self.app.toast("Refreshing libraries…")

    def menu_items(self):
        """The one pin menu order, plus Refresh."""
        rows = []
        lib = self._pin_target()
        if lib is not None:
            from .actions import pin_rows
            rows += pin_rows(self.app, (lib.server_id, lib.section_id), lib.title)
        rows.append(("Refresh", self.refresh_servers))
        return rows

    # ---------------------------------------------------------------- input
    def handle(self, a):
        self._focused()
        if a == inputs.BACK:
            self.app.back()                          # from the side panel: back to it
        elif a in (inputs.UP, inputs.DOWN):
            self._set_focus(self.focus + (1 if a == inputs.DOWN else -1))
        elif a in (inputs.LT, inputs.RT):
            self._set_focus(self.focus + (6 if a == inputs.RT else -6))
        elif a == inputs.OK:
            r = self._focused_row()
            if r is not None and r[0] == "lib":
                self.app.open_item(r[1])
            elif r is not None and r[0] == "livepin":
                self.app.open_guide()
            elif r is not None and r[0] == "watchpin":
                from .watchlist import WatchlistScreen
                self.app.push(WatchlistScreen(self.app))    # not a root: B comes back here
            elif r is not None and r[0] == "radiopin":
                from .radio import RadioScreen
                self.app.push(RadioScreen(self.app))
            elif r is not None and r[0] == "playlistpin":
                from .playlists import PlaylistsScreen
                self.app.push(PlaylistsScreen(self.app))
            elif r is not None and r[0] == "live":
                lu = getattr(self.app, "lineup", None)
                if lu is not None and lu.count():
                    from .chsetup import ManageScreen
                    self.app.push(ManageScreen(self.app))   # Channels opens Manage
                else:
                    self.app.open_livetv_setup()
            elif r is not None and r[0] == "add":
                from .stations import StationsScreen
                self.app.push(StationsScreen(self.app))
        elif a == inputs.X:
            lib = self._pin_target()
            if lib is not None:
                self.toggle_pin(lib)
        elif a == inputs.QUIT:
            self.app.quit()

    def update(self):
        return self.late_due()        # input and worker results redraw in the app

    def draw(self, s):
        draw.background(s)
        self.topbar(s, "More")
        r = self._focused_row()                      # resolves the focus by key
        rows = self.rows()
        listlayout.draw_list(self, s, rows, self.focus,
                             enabled=lambda r: r[0] in ("lib", "add", "live", "livepin",
                                                        "watchpin", "radiopin", "playlistpin"))
        lib = self._pin_target()
        if lib is not None and not getattr(self.app.sources, "local_images", False):
            pins = {(e["server"], e["section"]) for e in self._entries()}
            pinned = (lib.server_id, lib.section_id) in pins
            if self.is_pad:
                hints = [("A", "Open"), ("X", "Unpin" if pinned else "Pin"),
                         ("menu", "Options"), ("B", "Back")]
            else:
                hints = [("A", "Open"), ("menu", "Pin / Move"), ("B", "Back")]
        elif r is not None and r[0] in ("live", "add", "lib"):
            hints = [("A", "Open"), ("B", "Back")]
        else:
            hints = [("B", "Back")]
        self.hintbar(s, hints)
