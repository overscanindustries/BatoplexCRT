# Release notes

## 1.1 beta (`v1.1.0`)

[Install or update BatoplexCRT](docs/install.md) on Batocera 43 for x86_64.

### Browsing

- Home shows Plex title logos over a shaded backdrop. The next row stays in view when space permits.
- Title text stays in place if a logo arrives late. Seasons use the show logo when available.
- Video libraries and collections show four larger posters per row. Music and video libraries use the same compact tabs.
- Title pages group playback controls, ratings and cast. Episode pages show season tabs and a horizontal row of episode images.
- Search shows results beside the keyboard. The side panel opens Now Playing. Music, queues, playlists and Watchlist use the new layout.

### Playback and profiles

- Hold **Left** or **Right** to see preview frames when Plex supplies them. The pause screen and Up Next countdown also have new layouts.
- Remove a title from Continue Watching on the Plex server without marking it as played.
- Each profile can turn off **Title Logos** or turn on **4:3 Only** under **Settings > Appearance**.
- **4:3 Only** filters video browsing and episode lists. It does not change playback, channels or saved playlists.

### Batocera

- Ports shows the BatoplexCRT name and new cover art. The test patterns have updated controls and guides.
- The standard installer includes the spectrum visualizer. Optional [projectM builds](native/THIRD-PARTY.md#build-for-local-use) include 12 MilkDrop presets.

## 1.0 beta (`v1.0.0`)

First public beta of **BatoplexCRT** for Batocera 43 (`x86_64`) on 4:3 CRT TVs at 480i and 576i. See [docs/install.md](docs/install.md) to install or update.

### Highlights

- **Interlaced CRT interface:** Native 640×480 layout snapped to even scanlines with 2–4 px lines, Flicker Filter, on-TV Screen Calibration, nine built-in CRT Test Patterns with on-screen guides, and three high-contrast themes (`Stock`, `Midnight`, `Hearth`).
- **Plex browsing & `mpv` playback:** Multi-server Home, Search, and Watchlist; Plex Home profiles with PIN support; Skip Intro/Credits, Up Next, Passout Protection, Rewind on Resume, Night Audio, Sleep Timer, per-title Display Mode, multi-part direct play, and SD transcoding (`Original`, `Automatic`, or fixed 480p/576p bitrates).
- **Live TV Channels:** Auto-curated themed channels and marathons, custom daily schedules, on-screen Mini-Guide, and full EPG guide.
- **Music, Internet Radio & Visualizer:** Background music while browsing with queues, playlists, Library Radio, and ReplayGain; on-TV Internet Radio search plus `radio.m3u` support; automatic `mpv` audio spectrum visualizer and optional source-built projectM / MilkDrop visualizer with 12 bundled presets.
- **Six screen savers:** Aquarium, 1990s-style Local Weather (forecasts, maps, and radar), Bounce (DVD Video logo or library posters), Digital Rain, Pong, Starfield, and Shuffle.
- **Input support:** Controllers (including hot-plug/multi-controller support), keyboards, and USB media remotes with optional Button Hints.
