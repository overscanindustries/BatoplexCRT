<h1 align="center"><img src="art/batoplex-logo.png" width="480" alt="BatoplexCRT"></h1>

<p align="center"><strong>A Plex client for Batocera and 4:3 cathode-ray tube (CRT) televisions at 480i.</strong></p>

<p align="center">
  Batocera 43 (x86_64) · 480i &amp; 576i · Controller, Keyboard &amp; Remote · MIT
</p>

<p align="center">
  <a href="CHANGELOG.md">Release notes</a> ·
  <a href="#features">Features</a> ·
  <a href="#screen-savers">Screen savers</a> ·
  <a href="#install">Install</a> ·
  <a href="#controls">Controls</a> ·
  <a href="docs/configuration.md">Configuration</a> ·
  <a href="CONTRIBUTING.md">Contribute</a> ·
  <a href="SECURITY.md">Security</a>
</p>

| ![Home screen with Continue Watching](docs/images/home.png) | ![Movie detail page](docs/images/detail.png) |
|---|---|

**BatoplexCRT** draws a 640 × 480 interface with large text and thick lines.
Use a controller to browse Plex, play music, or build a channel guide from your own library.
Calibrate the picture on your television to keep controls and subtitles in view.

## Features

### Built for 480i CRTs

- **Anti-flicker layout** — Drawn natively at 640×480 with 2–4 px horizontal lines, text snapped to even scanlines, and an optional **Flicker Filter**.
- **Screen Calibration & Test Patterns** — Dial in overscan corners, subtitle height and size, and pixel shape right on the TV, then check black level (PLUGE), geometry, sharpness, and interlace with built-in test patterns.
- **Per-title Display Mode** — BatoplexCRT remembers **Full Picture**, **Partial Zoom**, or **Zoom to Fill** for each movie or show while keeping 4:3 video undistorted.

### Plex, controller-first

- **Multi-server Home & Search** — Unified Continue Watching, Recently Added, Recently Played, and Search across owned and shared servers, plus your Plex **Watchlist** matched to what's available on your servers.
- **Libraries & Title pages** — Sortable, filterable poster grids with A–Z jump, Recommendations, Collections, and Categories. Title pages show ratings, cast & crew, trailers, extras, similar titles, and optional show theme music.
- **Video playback with `mpv`** — Skip Intro and Skip Credits, chapter jumps, audio & subtitle switching, Up Next countdown, Passout Protection, Rewind on Resume, and **Original** or **480p** server conversion (fixed bitrate or **Automatic**).
- **[Videos in multiple files](docs/configuration.md#videos-in-multiple-files)** — Play, seek, and resume across files as one title at original quality.
- **Plex Home profiles** — Switch users with PIN protection or enable **Automatically Sign In**. Each profile keeps its own pinned libraries, playback preferences, and appearance.

### Channels, music & radio

- **[Channels](docs/configuration.md#channels)** — Turn your library into live TV. Auto-generate themed channels and marathons or schedule custom time blocks, then surf with an on-screen Mini-Guide or Full Guide.
- **Background Music** — Keep music playing while you browse, with album playback, Library Radio, volume leveling (ReplayGain), shuffle, repeat, **Play Queue** for music, and **Video Queue** & **Playlists** for video.
- **[Internet Radio](docs/configuration.md#radio)** — Search, preview, and save stations directly on the TV, or bring your own `radio.m3u`.
- **[Music Visualizer](docs/configuration.md#visualizer)** — Watch the audio spectrum while music or radio plays.

### Themes and audio

- **Themes & Button Hints** — Three high-contrast CRT themes (`Stock`, `Midnight`, and `Hearth`), standardized 12-hour clocks, and optional **Button Hints** throughout the app.
- **Night Audio & Sleep Timer** — Compress sudden volume spikes and lift dialogue for late-night watching (toggleable live from the playback menu), and stop playback after a set duration or at the end of an episode, video, or track.

| Episode selection | Theme selection |
|:---:|:---:|
| ![Season and episode list](docs/images/episodes.png) | ![Midnight theme preview](docs/images/themes.png) |

## Screen savers

Open **Settings > Screen Saver > Type** to preview all six screen savers.
Select **Preview Full Screen** to see your choice on the television.

| Aquarium | Weather |
|:---:|:---:|
| ![Fish, shrimp, and a snail in a planted tank](docs/images/aquarium.png) | ![Local Weather with sample conditions for Austin](docs/images/weather.png) |
| Choose a tank style, lighting, and feeding frequency. | See local conditions, forecasts, regional maps, and radar. |

| Bounce | Digital Rain |
|:---:|:---:|
| ![The default DVD Video logo on a black screen](docs/images/bounce.png) | ![Columns of green characters on a black screen](docs/images/digital-rain.png) |
| The **DVD Video Logo** changes color at each edge. You can also select library posters. | Choose the characters, color, size, speed, and density. |

| Pong | Starfield |
|:---:|:---:|
| ![Two paddles and a ball on the Pong court](docs/images/pong.png) | ![Stars moving out from the center of the screen](docs/images/starfield.png) |
| Watch two paddles play to 11 points. | Watch stars move toward you from the center of the screen. |

### Screen saver settings

| Settings > Screen Saver | Screen Saver > Type |
|:---:|:---:|
| ![Aquarium with Customize, Start After, and Preview Full Screen](docs/images/screen-saver-settings.png) | ![All six screen savers and Shuffle, with a live Bounce preview](docs/images/screen-saver-types.png) |

New installations start **Aquarium** after five minutes of inactivity.
Use **Shuffle** to switch between selected screen savers every 5, 10, or 30 minutes.
See [screen saver options](docs/configuration.md#screen-saver) for the Bounce and Shuffle settings.

## Install

<a href="art/batoplex-cover.png"><img src="art/batoplex-cover.png" align="right" width="176" alt="BatoplexCRT cover with a television and video cassette against mint and purple stripes"></a>

Use **Batocera 43 (`x86_64`)**, a Plex Media Server, and a controller, keyboard, or media remote.
Installation requires Secure Shell (SSH) access to Batocera.

1. Open [Releases](https://github.com/overscanindustries/BatoplexCRT/releases) for **1.0 beta** (version `1.0.0`).
2. Download `batoplex-1.0.0.tar.gz` and `batoplex-1.0.0.tar.gz.sha256` under **Assets**.
3. Follow the [verification and installation instructions](docs/install.md#verify-the-archive).
4. Open **Ports > Batoplex** in EmulationStation.
5. Enter the code at [plex.tv/link](https://plex.tv/link).

If the installer is unavailable, [build it from source](docs/install.md#build-from-source).
For an existing installation, read the [update instructions](docs/install.md#update).

BatoplexCRT keeps its files under `/userdata` and leaves your video modes unchanged.
To start it with Batocera, enable **Settings > Account & System > Start on Boot**.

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
| **Menu** | Options for focused item, then Settings | Playback menu | Mini-Guide, Full Guide, and channel options |
| **Hotkey + Start** | Exit | Stop | Stop |

- **Now Playing:** **B** returns while music keeps playing, **LT/RT** skip tracks, **Y** opens the visualizer, and **Down** accesses shuffle, repeat, and the queue.
- **Keyboard & media remote:** Arrow keys move, **Enter** selects, **Esc** / **Backspace** goes back, **Space** opens Menu, and media keys control music playback.

## Known limitations

- BatoplexCRT supports 480i and scales to 576i. It does not support 240p.
- Videos in multiple files require direct playback. Select **Original** if you normally use a fixed streaming quality.
- Automated tests cover 720 × 576. We need more reports from users with 576i televisions.
- The beta uses the mpv spectrum visualizer. It requires `parec` and does not include projectM or MilkDrop presets.
- The experimental [AirPlay client and bridge](tools/airplay/README.md) are available only in the source checkout.

## Tested hardware

BatoplexCRT has been tested on **Batocera 43.1** with a **Radeon R9 380X** at **641×480i** on a **14-inch CRT** over component video.

[Submit a hardware report](https://github.com/overscanindustries/BatoplexCRT/issues/new?template=hardware_report.yml) to share your results.
For a problem, [file a bug report](https://github.com/overscanindustries/BatoplexCRT/issues/new?template=bug_report.yml).
Remove private details from screenshots and log excerpts. [Report security issues privately](SECURITY.md).

<details>
<summary>Credits</summary>

- [240-MP](https://github.com/anthonycaccese/240-MP) by Anthony Caccese, whose Plex and `mpv` integration was the reference design for this project.
- [mpv](https://mpv.io), [pygame](https://www.pygame.org), and [Batocera](https://batocera.org).
- [projectM](https://github.com/projectM-visualizer/projectm) (LGPL-2.1) for the optional source build.
- [Barlow](https://github.com/jpt/barlow) fonts by The Barlow Project Authors (SIL OFL 1.1).
- [Noto Sans JP](https://github.com/notofonts/noto-cjk) (SIL OFL 1.1), a subset for the Digital Rain screen saver.
- [Liberation Sans Bold](https://github.com/liberation-fonts/liberation-fonts) for Weather (SIL OFL 1.1).
- [Weather data providers](docs/configuration.md#weather) and [map and artwork credits](art/NOTICE.md).

Contributors used [Claude Code](https://claude.com/claude-code) and Codex for development, tests, and documentation.

</details>

## License

The application uses the [MIT license](LICENSE). Fonts use the SIL Open Font License 1.1.
See the [optional projectM license and build instructions](native/THIRD-PARTY.md).

<sub>Not affiliated with Plex, Inc. or the Batocera project. Plex is a trademark of Plex, Inc. The DVD Video logo is a trademark of DVD Format/Logo Licensing Corporation. See [art/NOTICE.md](art/NOTICE.md).</sub>
