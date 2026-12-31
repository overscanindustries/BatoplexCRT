"""Record a private Plex fixture once. Render the documentation screens offline."""
import argparse
import io
import json
import os
import time
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

import pygame

from batoplex import anim, config, images, plex, theme, tokens
from batoplex.model import Item, Logo, Row
from batoplex.screens import Screen
from batoplex.screens.detail import DetailScreen
from batoplex.screens.episodes import EpisodeScreen
from batoplex.screens.home import HomeScreen
from batoplex.screens.library import LibraryScreen
from batoplex.sources import Sources

MOVIES = [("Jurassic Park", 1993), ("Hackers", 1995), ("Liquid Sky", 1982),
          ("Prayer of the Rollerboys", 1991), ("Akira", 1988), ("The Fifth Element", 1997),
          ("Blade Runner", 1982), ("RoboCop", 1987)]
SHOWS = [("Cowboy Bebop", 1998), ("Twin Peaks", 1990), ("Batman: The Animated Series", 1992),
         ("The X-Files", 1993), ("Neon Genesis Evangelion", 1995), ("Sailor Moon", 1992)]


def select(provider):
    """Take the first exact match in Plex library order. Keep the requested order."""
    wanted = {("movie", *v) for v in MOVIES} | {("show", *v) for v in SHOWS}
    found = {}
    for lib in provider.libraries():
        if provider.section_type(lib) not in ("movie", "show"):
            continue
        start = 0
        while wanted:
            page, total = provider.library_page(lib, "titleSort", {}, start, 200)
            for item in page:
                key = item.type, item.title, item.year
                if key in wanted:
                    found[key] = item
                    wanted.remove(key)
            start += len(page)
            if not page or start >= total:
                break
        if not wanted:
            break
    if wanted:
        raise SystemExit("Missing titles: " + ", ".join(k[1] for k in sorted(wanted)))
    return ([found[("movie",) + v] for v in MOVIES], [found[("show",) + v] for v in SHOWS])


def record(provider, refs):
    movies, shows = select(provider)
    detail = provider.details(movies[4])
    seasons = provider.seasons(shows[0].id)
    first = next(s for s in seasons if s.index == 1)
    episodes = provider.episodes(first.id)

    def group(name, items):
        # Only copy displayed fields. Replace every provider identifier with a local key.
        rows = []
        for i, item in enumerate(items):
            key = f"{name}-{i}"
            row = dict(id=key, type=item.type, title=item.title, year=item.year,
                       duration_ms=item.duration_ms, content_rating=item.content_rating,
                       season_index=item.season_index, index=item.index)
            if name in ("detail", "episodes"):
                row.update(summary=item.summary, ratings=item.ratings)
            for field in ("poster", "art", "logo", "still"):
                ref = getattr(item, field)
                if ref:
                    row[field] = alias = f"{key}-{field}"
                    refs[alias] = ref
            rows.append(row)
        return rows

    return dict(movies=group("movies", movies), shows=group("shows", shows),
                detail=group("detail", [detail]), people=group("people", detail.extra["people"][:8]),
                trailer=any(c.extra.get("subtype") == "trailer" for c in provider.extras(detail)),
                seasons=group("seasons", seasons), episodes=group("episodes", episodes[:5]))


class Artwork:
    """Keep the original Plex bytes at each size the app requests."""
    local_images = True

    def __init__(self, path, source, refs):
        self.path, self.source, self.refs = path, source, refs
        self.errors = set()

    def image(self, ref, width, height):
        key = ref.key if isinstance(ref, Logo) else ref
        if not isinstance(key, str) or not key.isascii() or not key.replace("-", "").isalnum():
            raise ValueError("Invalid artwork key")
        path = self.path / f"{key}-{width}x{height}.img"
        self.errors.add(path.name)
        if not path.exists() and self.source:
            data = self.source.image(self.refs[key], width, height)
            if data:
                path.write_bytes(data)
        image = pygame.image.load(io.BytesIO(path.read_bytes()), "x.jpg")
        self.errors.discard(path.name)
        return image


def pages(app, data):
    def items(group):
        result = []
        for row in data[group]:
            item = Item(**row)
            if item.logo:
                item.logo = Logo(None, item.logo)
            item.ratings = [plex.Rating(*r) for r in item.ratings]
            result.append(item)
        return result

    movies, shows = items("movies"), items("shows")
    for index, name in enumerate(("home", "hackers", "liquid-sky", "rollerboys")):
        row = [movies[index]] + movies[:index] + movies[index + 1:]
        yield name, HomeScreen(app, rows=[Row("movie", "Cult Classics", row),
                                         Row("show", "TV Shows", shows)])
    film = items("detail")[0]
    film.extra["people"] = items("people")
    extras = [Item("trailer", "clip", "Trailer", extra={"subtype": "trailer"})] if data["trailer"] else []
    seasons, episodes = items("seasons"), items("episodes")
    provider = SimpleNamespace(details=lambda item: item, extras=lambda item: extras,
                               seasons=lambda sid: seasons, episodes=lambda sid: episodes)
    app.provider_for = lambda item: provider
    yield "detail", DetailScreen(app, film)

    episodes[0].season_id = next(s.id for s in seasons if s.index == 1)
    app.sources = SimpleNamespace(provider=lambda sid: provider)
    show = shows[0]
    yield "episodes", EpisodeScreen(app, show.id, show.title, focus_episode=episodes[0], show=show)

    grid = sorted(movies, key=lambda item: item.title.removeprefix("The "))
    letters = Counter(item.title.removeprefix("The ")[0] for item in grid)
    app.sources = SimpleNamespace(section_type=lambda lib: "movie", library_meta=lambda lib: {},
                                  first_characters=lambda lib, f: list(letters.items()),
                                  library_page=lambda lib, sort, f, i, n: (grid[i:i+n], len(grid)))
    app.lib_tabs = {(None, 1): 1}
    yield "library", LibraryScreen(app, Item("library", "library", "Movies", section_id=1), root=True)


def render(data, artwork, settings, out):
    theme.apply(settings)
    cache = images.ImageCache(artwork, None, workers=0, prune_disk=False)
    app = SimpleNamespace(settings=settings, images=cache, sources=None, music=None,
                          watch_visible=lambda: False, src_gen=1, top=None)
    canvas = pygame.Surface((tokens.MODE_W, tokens.MODE_H))
    out.mkdir(parents=True, exist_ok=True)
    try:
        # The same frame clock and image pipeline run for a cold cache and a replay.
        with patch.object(Screen, "run_bg", lambda self, fn, done, fail=None: done(fn())), \
                patch.object(anim, "fixed", True):
            for name, page in pages(app, data):
                app.top = page
                for _ in range(60):
                    anim.tick()
                    cache.pump(budget_s=60)
                    page.update()
                    page.draw(canvas)
                if artwork.errors or cache.pending or cache.failed:
                    raise SystemExit(f"Incomplete artwork for {name}: {sorted(artwork.errors)}")
                pygame.image.save(canvas.subsurface((0, 0, 640, 480)), str(out / (name + ".png")))
                print(name, flush=True)
    finally:
        cache.close()


def show(path):
    """Show one frame on the existing desktop without changing the video mode."""
    os.environ["SDL_VIDEO_WINDOW_POS"] = "0,0"
    frame = pygame.image.load(str(path))
    pygame.display.init()
    try:
        pygame.display.set_caption("BatoplexCRT Photo")
        size = pygame.display.get_desktop_sizes()[0]
        screen = pygame.display.set_mode(size, pygame.NOFRAME)
        pygame.mouse.set_visible(False)
        screen.fill((0, 0, 0))
        screen.blit(frame, frame.get_rect(center=screen.get_rect().center))
        pygame.display.flip()
        end = time.monotonic() + 600
        while time.monotonic() < end:
            if pygame.event.wait(250).type in (pygame.QUIT, pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
                break
    finally:
        pygame.display.quit()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for action in ("record", "render"):
        sub = commands.add_parser(action)
        sub.add_argument("fixture", type=Path, help="Private folder outside the repository")
        sub.add_argument("output", type=Path, help="Directory for the PNG files")
    commands.add_parser("show").add_argument("image", type=Path)
    args = parser.parse_args()
    if args.command == "show":
        return show(args.image)

    with TemporaryDirectory() as temp:
        settings = config.Settings(str(Path(temp) / "settings.json"))
    settings["safe"] = dict(tokens.SAFE)
    settings["title_logos"] = True
    settings["theme"] = "stock"
    settings["button_hints"] = False
    path = args.fixture / "screens.json"
    refs, source = {}, None
    if args.command == "record":
        if args.fixture.resolve().is_relative_to(Path(config.APP_DIR).resolve()):
            parser.error("Keep the private fixture outside the app or repository.")
        if args.fixture.exists():
            parser.error("Choose a new fixture directory.")
        try:
            auth = json.loads((Path(config.data_dir()) / "auth.json").read_text())
            sid = auth["home_server"]
            server = auth["servers"][sid]
            provider = plex.PlexProvider(server["url"], server["token"], auth["client_id"],
                                         settings, server_id=sid)
        except (FileNotFoundError, KeyError):
            parser.error("Sign in to Plex and select a home server first.")
        provider.migrate = False
        source = Sources([provider])
        data = record(provider, refs)
        args.fixture.mkdir(mode=0o700, parents=True)
    else:
        data = json.loads(path.read_text())
    render(data, Artwork(args.fixture, source, refs), settings, args.output)
    if args.command == "record":
        path.write_text(json.dumps(data, indent=2) + "\n")


if __name__ == "__main__":
    main()
