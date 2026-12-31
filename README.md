<h1 align="center"><img src="art/batoplex-logo.png" width="480" alt="BatoplexCRT"></h1>

<p align="center"><strong>A Plex client built for Batocera and 4:3 CRT TVs.</strong></p>

<p align="center">
  <a href="https://github.com/overscanindustries/BatoplexCRT/releases"><img src="https://img.shields.io/github/v/release/overscanindustries/BatoplexCRT?style=for-the-badge&amp;labelColor=30384A&amp;color=7446D8" alt="Latest release"></a>
  <a href="https://github.com/overscanindustries/BatoplexCRT/actions/workflows/ci.yml?query=branch%3Amain"><img src="https://img.shields.io/github/actions/workflow/status/overscanindustries/BatoplexCRT/ci.yml?branch=main&amp;label=CI&amp;style=for-the-badge&amp;labelColor=30384A" alt="CI status"></a>
  <a href="#hardware"><img src="https://img.shields.io/badge/Batocera-43-0E8074?style=for-the-badge&amp;labelColor=30384A" alt="Batocera 43"></a>
  <a href="#hardware"><img src="https://img.shields.io/badge/PC-x86__64-0E8074?style=for-the-badge&amp;labelColor=30384A" alt="PC, x86_64"></a>
  <a href="#hardware"><img src="https://img.shields.io/badge/CRT-480i_%7C_576i-0E8074?style=for-the-badge&amp;labelColor=30384A" alt="CRT, 480i or 576i"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-7446D8?style=for-the-badge&amp;labelColor=30384A" alt="MIT License"></a>
</p>

<p align="center">Needs a PC with analog video output. <strong>HDMI and Raspberry Pi are not supported.</strong></p>

<p align="center">
  <a href="#hardware">Hardware</a> ·
  <a href="#features">Features</a> ·
  <a href="#screen-savers">Screen savers</a> ·
  <a href="#install">Install</a> ·
  <a href="#controls">Controls</a> ·
  <a href="docs/configuration.md">Configuration</a> ·
  <a href="CHANGELOG.md">Release notes</a> ·
  <a href="CONTRIBUTING.md">Contribute</a>
</p>

<p align="center">
  <img src="docs/images/trinitron.jpg" width="500" alt="Jurassic Park on the BatoplexCRT Home screen, photographed on a Sony Trinitron at 480i">
</p>

**BatoplexCRT** displays your Plex library at 640×480 on an interlaced 4:3 television. It plays video with `mpv` and can turn your library into live TV channels. It also includes calibration patterns and retro screen savers.

## Hardware

BatoplexCRT runs on a PC connected to a standard-definition CRT TV through an analog video output.

| | You need | Not supported |
|---|---|---|
| **Computer** | 64-bit Intel or AMD PC (`x86_64`) | Raspberry Pi and other ARM boards |
| **Graphics** | A card that can output 15 kHz video, such as these [AMD](https://github.com/ZFEbHVUE/Batocera-CRT-Script/wiki/Supported-AMD-dGPUs-&-APUs) and [NVIDIA](https://github.com/ZFEbHVUE/Batocera-CRT-Script/wiki/Supported-NVIDIA-Maxwell-Cards-%28Proprietary-Driver%29) models | Intel integrated graphics (not supported by Batocera-CRT-Script) |
| **Video output** | VGA, DVI-I, or DisplayPort with a compatible DAC | [HDMI](https://github.com/ZFEbHVUE/Batocera-CRT-Script/wiki/Why-HDMI-Is-Not-Used-for-CRT-Output), including HDMI-to-AV converters |
| **Display** | CRT TV at 480i or 576i | Flat panels; 240p output |
| **System** | Batocera 43, already set up for your CRT | Other versions are untested |

[Batocera-CRT-Script](https://github.com/ZFEbHVUE/Batocera-CRT-Script) is the recommended way to set up the CRT picture. Most TVs also need an [adapter or transcoder](https://github.com/ZFEbHVUE/Batocera-CRT-Script/wiki/Recommended-Adapters,-Sync-Solutions-&-Transcoders) from VGA to component, S-Video, composite, or SCART.

- **Suggested minimum:** Intel Core i5-4590 or similar, with 4 GB of RAM. This is an estimate from benchmarks, not a tested setup.
- **Tested on:** Ryzen 5 2600, 16 GB of RAM, and a Radeon R9 380 over DVI-I.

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

| Home | Title details |
|:---:|:---:|
| ![Jurassic Park on Home with the next row in view](docs/images/home.png) | ![Akira with playback controls and cast](docs/images/detail.png) |
| **Video library** | **Cowboy Bebop** |
| ![Four posters per row with Akira selected](docs/images/library.png) | ![Season 1 with Asteroid Blues selected](docs/images/episodes.png) |

*The [browsing screenshots](docs/screenshots.md) use selected titles and artwork from Plex. The artwork belongs to its respective owners.*

- **Home** shows the title logo, backdrop and a preview of the next row. Press **Down** to move to that row.
- **Library** and **Collections** show four video posters per row. Use the tabs to browse recommendations, titles, collections or categories.
- **Search** and **Watchlist** work across owned and shared servers. Plex Home supports profiles, PIN codes and automatic sign-in.
- **Settings > Appearance** includes **Title Logos** and **4:3 Only**. Each profile has its own settings.
- **Continue Watching** shows the time left. Use the item menu to remove a title from that Plex server’s list without marking it as played.
- Hold **Left** or **Right** during playback to see preview images when Plex supplies them.
- Playback includes Skip Intro, Skip Credits, chapter jumps, audio and subtitle selection, Up Next, Passout Protection, Rewind on Resume, Night Audio and Sleep Timer.
- Play files directly, including [multi-part videos](docs/configuration.md#multi-part-videos), or let the server transcode them. Select `Original`, `Automatic` or a fixed bitrate.

### Live TV channels, music, and radio

- **[Channels](docs/configuration.md#channels):** Auto-generate themed channels (Sitcoms, Cartoons, Sci-Fi, Horror, 80s/90s TV, Anime, marathons) or build custom daily schedules, then channel-surf with an on-screen Mini-Guide or full EPG guide.
- **Music & Queues:** Keep music playing in the background while you browse, with album playback, Library Radio, ReplayGain volume leveling, shuffle, repeat, and editable music and video queues and playlists.
- **[Internet Radio](docs/configuration.md#radio):** Search, preview, and save stations on the TV, or add your own with `radio.m3u`.
- **[Music Visualizer](docs/configuration.md#visualizer):** Automatic `mpv` audio spectrum during music and radio playback, plus an optional [projectM / MilkDrop build](native/THIRD-PARTY.md#build-for-local-use) with [12 bundled presets](native/presets) and support for your own `.milk` files.
- **Themes:** Three high-contrast CRT palettes (`Stock`, `Midnight`, `Hearth`).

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

> **Before you install:** Batocera's own menu must already display correctly on your CRT. BatoplexCRT does not create the CRT signal.

You need [supported hardware](#hardware), a Plex Media Server, and SSH access to your Batocera box. BatoplexCRT installs under `/userdata` and leaves your system overlay and video modes untouched.

1. Download `batoplex-1.1.0.tar.gz` and `batoplex-1.1.0.tar.gz.sha256` from [Releases](https://github.com/overscanindustries/BatoplexCRT/releases).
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

## Notes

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
