<h1 align="center"><img src="art/batoplex-logo.png" width="480" alt="BatoplexCRT"></h1>

<p align="center"><strong>A Plex client built for Batocera and 4:3 CRT TVs.</strong></p>

<p align="center">
  Batocera 43 (x86_64) · 480i &amp; 576i · Controller, Remote &amp; Keyboard · MIT
</p>

<p align="center">
  <a href="#features">Features</a> ·
  <a href="#screen-savers">Screen savers</a> ·
  <a href="#install">Install</a> ·
  <a href="#controls">Controls</a> ·
  <a href="docs/configuration.md">Configuration</a> ·
  <a href="CHANGELOG.md">Release notes</a> ·
  <a href="CONTRIBUTING.md">Contribute</a>
</p>

| ![Home screen with Continue Watching](docs/images/home.png) | ![Movie detail page for The Last Orbit](docs/images/detail.png) |
|---|---|

**BatoplexCRT** renders a native 640×480 interface tuned for interlaced 4:3 televisions, plays video through `mpv`, turns your Plex libraries into live TV channels, and ships with built-in CRT calibration patterns and retro screen savers.

## Features

### Made for interlaced CRTs

- Native 640×480 layout with large type, 2–4 px horizontal lines, even-scanline snapping, and an optional Flicker Filter (`Off`, `Light`, `Normal`).
- On-TV **Screen Calibration** for overscan corners, subtitle height and size, and pixel aspect ratio.
- Nine built-in **Test Patterns** (Classic Grid, Monoscope, Black Level / PLUGE, White Level, Gray Ramp, SMPTE Color Bars, Color Purity, Sharpness, and Fine Detail) with on-screen setup guides and live Flicker Filter preview.
- Per-title **Display Mode** (`Full Picture`, `Partial Zoom`, `Zoom to Fill`) that keeps 4:3 video undistorted while remembering your framing choice per movie or show.

| Live TV Channels guide | Monoscope CRT test pattern |
|:---:|:---:|
| ![Channels EPG guide showing themed channels and schedule](docs/images/channels.png) | ![Monoscope CRT geometry and beam-alignment test pattern](docs/images/test-patterns.png) |

### Plex browsing and playback

- Home shows the selected title and a preview of the next row when space permits. Press Down to move to that row.
- Open the side panel for Now Playing. Use the item menu to remove a title from Continue Watching.
- **Settings > Appearance** includes **Title Logos** and **4:3 Only**. Each profile has its own settings.
- Hold **Left** or **Right** to see a preview while seeking when Plex has preview images.

- Multi-server Home, Search, and Watchlist across owned and shared servers, plus Plex Home profiles with PIN support and optional auto sign-in.
- Sortable, filterable libraries with A–Z jump, Recommendations, Collections, and Categories. Title pages include ratings, cast & crew, trailers, extras, similar titles, and optional show theme music.
- `mpv` playback with Skip Intro and Skip Credits, chapter jumps, audio and subtitle switching, Up Next countdown, Passout Protection, Rewind on Resume, Night Audio (dialogue lift and dynamic range compression), and a Sleep Timer.
- Supports direct play (including [multi-part files](docs/configuration.md#multi-part-videos)) or server transcoding at `Original`, `Automatic`, or fixed SD bitrates (480p/576p).

### Live TV channels, music, and radio

- **[Channels](docs/configuration.md#channels):** Auto-generate themed channels (Sitcoms, Cartoons, Sci-Fi, Horror, 80s/90s TV, Anime, marathons) or build custom daily schedules, then channel-surf with an on-screen Mini-Guide or full EPG guide.
- **Music & Queues:** Keep music playing in the background while you browse, with album playback, Library Radio, ReplayGain volume leveling, shuffle, repeat, and editable music and video queues and playlists.
- **[Internet Radio](docs/configuration.md#radio):** Search, preview, and save stations on the TV, or add your own with `radio.m3u`.
- **[Music Visualizer](docs/configuration.md#visualizer):** Automatic `mpv` audio spectrum during music and radio playback, plus an optional [projectM / MilkDrop build](native/THIRD-PARTY.md#build-for-local-use) with [12 bundled presets](native/presets) and support for your own `.milk` files.
- **Themes:** Three high-contrast CRT palettes (`Stock`, `Midnight`, `Hearth`).

| Episode list | Midnight theme |
|:---:|:---:|
| ![Season and episode list for Below the Tide](docs/images/episodes.png) | ![Midnight theme preview](docs/images/themes.png) |

## Screen savers

Preview and customize all six screen savers in **Settings > Screen Saver** (default: **Aquarium** after 5 minutes). Use **Shuffle** to rotate through your picks every 5, 10, or 30 minutes.

| Aquarium | Weather |
|:---:|:---:|
| ![Animated 16-bit planted aquarium with fish, shrimp, and bubbles](docs/images/aquarium.gif) | ![Animated 1990s cable-TV style local weather forecast](docs/images/weather.gif) |
| 16-bit pixel-art planted tank with day/night lighting and feeding. | 1990s cable-TV forecast loop with regional maps, radar, and scrolling ticker. |

| Bounce | Digital Rain |
|:---:|:---:|
| ![Animated DVD Video logo bouncing and changing color](docs/images/bounce.gif) | ![Animated green katakana digital rain](docs/images/digital-rain.gif) |
| Color-changing DVD Video logo or posters from your pinned libraries. | Falling katakana, Latin, or binary columns with customizable color and density. |

| Pong | Starfield |
|:---:|:---:|
| ![Animated classic Pong attract mode](docs/images/pong.gif) | ![Animated 3D starfield screen saver](docs/images/starfield.gif) |
| Classic attract-mode rally with burn-in drift protection. | 1990s desktop starfield rendered natively at 240p. |

## Install

Requires **Batocera 43 (`x86_64`)** already set up for CRT output (typically with [Batocera-CRT-Script](https://github.com/ZFEbHVUE/Batocera-CRT-Script)), a Plex Media Server, and SSH access to your Batocera box. BatoplexCRT does not configure 15 kHz video output itself; it installs under `/userdata` and leaves your system overlay and video modes untouched.

1. Download `batoplex-1.0.0.tar.gz` and `batoplex-1.0.0.tar.gz.sha256` from [Releases](https://github.com/overscanindustries/BatoplexCRT/releases).
2. Follow the [installation guide](docs/install.md) to verify the archive and run `install.sh` over SSH.
3. Open **Ports > BatoplexCRT** in EmulationStation and link your account at [plex.tv/link](https://plex.tv/link).

To launch automatically with Batocera, enable **Settings > Account & System > Start on Boot**. See [docs/install.md](docs/install.md#update) for updates, removal, and building from source.

## Controls

| Button | Browse | Video playback | Channels |
|---|---|---|---|
| **D-pad / Stick** | Move | Left/Right −10 s / +30 s (hold to scrub); Up/Down opens bar | Up/Down changes channel |
| **A / OK** | Select (hold for menu) | Open control bar; press again to pause | Info banner; press again to pause |
| **B / Back** | Back (opens side panel on Home) | Close controls, or stop playback | Close banner, then open guide |
| **X** | Sort, episode details, pin, or preview radio | Audio track | — |
| **Y** | Search (Home), filter, or mark played | Subtitles | — |
| **LB / RB** | Previous / next tab, season, or library | — | **LB** last channel; **RB** Mini-Guide |
| **LT / RT** | Previous / next letter (library) | Previous / next chapter | — |
| **Start / Menu** | Item options, then Settings | Playback menu | Guide and channel options |
| **Hotkey + Start** | Exit | Stop | Stop |

- **Now Playing:** **B** keeps music playing while you browse, **LT / RT** skip tracks, **Y** opens the visualizer, and **Down** opens the queue.
- **Media remotes & keyboards:** Arrow keys move, **Enter** selects, **Esc / Backspace** goes back, **Space** or **M** opens Menu, **Q / E** (or **PageUp / PageDown**) map to **LB / RB**, and **[ / ]** map to **LT / RT**. Standard USB remote media keys (Play/Pause, Stop, Next, Previous, Rewind, Fast Forward) work directly, and basic remotes can reach every action through **Menu**.

## Compatibility & notes

- Targets **Batocera 43 (`x86_64`)** at **480i** and scales cleanly to **576i** (240p is not supported).
- The standard installer uses `mpv` and `parec` for the audio spectrum. To use MilkDrop, [build BatoplexCRT with projectM](native/THIRD-PARTY.md#build-for-local-use).
- The experimental [AirPlay bridge](tools/airplay/README.md) is available from source.
- Have a working setup or hit an issue? Submit a [hardware report](https://github.com/overscanindustries/BatoplexCRT/issues/new?template=hardware_report.yml) or [bug report](https://github.com/overscanindustries/BatoplexCRT/issues/new?template=bug_report.yml), and please scrub private addresses/tokens from logs. Report vulnerabilities privately via [SECURITY.md](SECURITY.md).

<details>
<summary>Credits</summary>

- [240-MP](https://github.com/anthonycaccese/240-MP) by Anthony Caccese, whose Plex and `mpv` integration inspired this project.
- [MisterZine](https://github.com/matijaerceg/misterzine-plex-core) by Matija Erceg, for CRT UX inspiration.
- [mpv](https://mpv.io), [pygame](https://www.pygame.org), and [Batocera](https://batocera.org).
- [projectM](https://github.com/projectM-visualizer/projectm) (LGPL-2.1) and the [MilkDrop preset authors](native/THIRD-PARTY.md#milkdrop-presets) for the optional music visualizer.
- [Barlow](https://github.com/jpt/barlow), [Noto Sans JP](https://github.com/notofonts/noto-cjk) (Digital Rain subset), and [Liberation Sans Bold](https://github.com/liberation-fonts/liberation-fonts) (SIL OFL 1.1).
- [Weather data providers](docs/configuration.md#weather) and [map & artwork notices](art/NOTICE.md).

</details>

## License

BatoplexCRT is licensed under the [MIT License](LICENSE). Bundled fonts use the SIL Open Font License 1.1; see [native/THIRD-PARTY.md](native/THIRD-PARTY.md) for optional projectM licensing.

<sub>Not affiliated with Plex, Inc. or the Batocera project. Plex is a trademark of Plex, Inc. The DVD Video logo is a trademark of DVD Format/Logo Licensing Corporation. See [art/NOTICE.md](art/NOTICE.md).</sub>
