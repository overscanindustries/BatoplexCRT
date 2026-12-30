<h1 align="center"><img src="art/batoplex-logo.png" width="480" alt="BatoplexCRT"></h1>

<p align="center"><strong>A Plex client for Batocera, built from scratch for 4:3 CRT televisions at 480i.</strong></p>

<p align="center">
  Batocera 43 (x86_64) · 480i &amp; 576i · Controller, Keyboard &amp; Remote · MIT
</p>

<p align="center">
  <a href="#features">Features</a> ·
  <a href="#install">Install</a> ·
  <a href="#controls">Controls</a> ·
  <a href="docs/configuration.md">Configuration</a> ·
  <a href="CONTRIBUTING.md">Contribute</a> ·
  <a href="SECURITY.md">Security</a>
</p>

| ![Home screen with Continue Watching](docs/images/home.png) | ![Movie detail page](docs/images/detail.png) |
|---|---|

Modern Plex apps assume widescreen HDTVs — 1-pixel borders shimmer at 480i, fine text gets lost in overscan, and 16:9 grids waste half a 4:3 tube. **BatoplexCRT** renders a controller-first 640×480 interface with thick lines, even-row text, built-in CRT calibration, and a live-TV channel guide powered by your own Plex library.

## Features

### Built for 480i CRTs

- **Anti-flicker layout** — Drawn natively at 640×480 with 2–4 px horizontal lines, text snapped to even scanlines, and an optional **Flicker Filter**.
- **Screen Calibration & Test Patterns** — Dial in overscan corners, subtitle height and size, and pixel shape right on the TV, then check black level (PLUGE), geometry, sharpness, and interlace with built-in test patterns.
- **Per-title Display Mode** — BatoplexCRT remembers **Full Picture**, **Partial Zoom**, or **Zoom to Fill** for each movie or show while keeping 4:3 video undistorted.

### Plex, controller-first

- **Multi-server Home & Search** — Unified Continue Watching, Recently Added, Recently Played, and Search across owned and shared servers, plus your Plex **Watchlist** matched to what's available on your servers.
- **Libraries & Title pages** — Sortable, filterable poster grids with A–Z jump, Recommendations, Collections, and Categories. Title pages show ratings, cast & crew, trailers, extras, similar titles, and optional show theme music.
- **Full `mpv` playback** — Skip Intro and Skip Credits, chapter jumps, audio & subtitle switching, Up Next countdown, Passout Protection, Rewind on Resume, and **Original** or **480p** server conversion (fixed bitrate or **Automatic**).
- **Plex Home profiles** — Switch users with PIN protection or enable **Automatically Sign In**. Each profile keeps its own pinned libraries, playback preferences, and appearance.

### Channels, music & radio

- **[Channels](docs/configuration.md#channels)** — Turn your library into live TV. Auto-generate themed channels and marathons or schedule custom time blocks, then surf with an on-screen Mini-Guide or Full Guide.
- **Background Music** — Keep music playing while you browse, with album playback, Library Radio, volume leveling (ReplayGain), shuffle, repeat, **Play Queue** for music, and **Video Queue** & **Playlists** for video.
- **[Internet Radio](docs/configuration.md#radio)** — Search, preview, and save stations directly on the TV, or bring your own `radio.m3u`.
- **[Music Visualizer](docs/configuration.md#visualizer)** — Watch the audio spectrum while music or radio plays.

### Themes, audio & screen savers

- **Themes & Button Hints** — Three high-contrast CRT themes (`Stock`, `Midnight`, and `Hearth`), standardized 12-hour clocks, and optional **Button Hints** on browse screens.
- **Night Audio & Sleep Timer** — Compress sudden volume spikes and lift dialogue for late-night watching (toggleable live from the playback menu), and stop playback after a set duration or at the end of an episode, video, or track.
- **11 [Screen Savers](docs/configuration.md#screen-saver)** — Includes a customizable **Aquarium**, a live local **Weather** forecast with music, **Library Art**, **Bounce**, **Digital Rain**, **Fireplace**, and **Starfield**. Preview full screen or **Shuffle** your favorites.

| ![Episode selection](docs/images/episodes.png) | ![Aquarium screen saver](docs/images/aquarium.png) |
|---|---|

## Install

<img src="art/batoplex-cover.png" align="right" width="144" alt="BatoplexCRT cover in Ports">

**Requirements:** **Batocera 43 (`x86_64`)**, a Plex Media Server, and a controller, keyboard, or media remote. Built for **480i** on a 4:3 TV (scales to **576i** on PAL sets; **240p** is not supported).

Look for **0.1.1 beta** on the [Releases page](https://github.com/overscanindustries/BatoplexCRT/releases). Download the installer and its checksum together. You can also [build from source](docs/install.md#build-from-source).

1. Follow the [installation guide](docs/install.md) to verify and install the archive.
2. Open **Ports > Batoplex** in EmulationStation.
3. Enter the link code at [plex.tv/link](https://plex.tv/link).

Everything installs cleanly under `/userdata` and never touches `/boot`, `/usr`, `/etc`, or your CRT video modes. Enable **Settings > Account & System > Start on Boot** to launch straight into BatoplexCRT when Batocera starts.

<br clear="right">

## Controls

| Button | Browse | Playback | Channels |
|---|---|---|---|
| **D-pad** | Move | Left/Right −10 s / +30 s (hold to scrub); Up/Down opens control bar | Up/Down changes channel |
| **A** | Select (hold for options) | Open control bar; press again to pause | Info banner; press again to pause |
| **B** | Back (side panel on Home; **B** closes panel opened via **Left**) | Close visible controls. Press once with controls hidden to stop. | Close banner, then open guide |
| **X** | Sort (library), episode details, pin (More), preview (Radio) | Audio track | — |
| **Y** | Search (Home), filter (library, Watchlist), mark played | Subtitles | — |
| **LB / RB** | Previous / next tab, season, or library | — | **LB** last channel; **RB** Mini-Guide over picture |
| **LT / RT** | Previous / next letter (library) | Previous / next chapter | — |
| **Menu** | Options for focused item, then Settings | Playback menu | — |
| **Hotkey + Start** | Exit | Stop | Stop |

- **Now Playing:** **B** returns while music keeps playing, **LT/RT** skip tracks, **Y** opens the visualizer, and **Down** accesses shuffle, repeat, and the queue.
- **Keyboard & media remote:** Arrow keys move, **Enter** selects, **Esc** / **Backspace** goes back, **Space** opens Menu, and media keys control music playback.

## Known limitations

- The beta targets Batocera 43 on `x86_64`. It does not support 240p.
- Automated tests cover 720 × 576. We need more reports from users with 576i televisions.
- The beta uses the mpv spectrum visualizer. It requires `parec` and does not include projectM or MilkDrop presets.
- An update replaces the previous packaged visualizer. It keeps your files in `data/visualizer/`.

## Tested hardware

BatoplexCRT has been tested on **Batocera 43.1** with a **Radeon R9 380X** at **641×480i** on a **14-inch CRT** over component video.

Running it on another GPU, DAC, or CRT? [Submit a hardware report](https://github.com/overscanindustries/BatoplexCRT/issues/new?template=hardware_report.yml).

<details>
<summary>Credits</summary>

- [240-MP](https://github.com/anthonycaccese/240-MP) by Anthony Caccese, whose Plex and `mpv` integration was the reference design for this project.
- [mpv](https://mpv.io), [pygame](https://www.pygame.org), and [Batocera](https://batocera.org).
- [projectM](https://github.com/projectM-visualizer/projectm) (LGPL-2.1) for the optional source build.
- [Barlow](https://github.com/jpt/barlow) fonts by The Barlow Project Authors (SIL OFL 1.1).
- [Noto Sans JP](https://github.com/notofonts/noto-cjk) (SIL OFL 1.1), a subset for the Digital Rain screen saver.

Much of the code is written with [Claude Code](https://claude.com/claude-code), Anthropic's AI coding tool.

</details>

## License

MIT. Fonts are licensed under SIL OFL 1.1, and the optional projectM library is licensed under LGPL-2.1.

<sub>Not affiliated with Plex, Inc. or the Batocera project. Plex is a trademark of Plex, Inc. The DVD Video logo is a trademark of DVD Format/Logo Licensing Corporation. See [art/NOTICE.md](art/NOTICE.md).</sub>
