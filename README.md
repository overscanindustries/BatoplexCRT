<h1 align="center"><img src="art/batoplex-logo.png" width="480" alt="BatoplexCRT"></h1>

<p align="center">A Plex client for Batocera, designed for 4:3 cathode-ray tube (CRT) televisions at 480i.</p>

<p align="center">
  <a href="#features">Features</a> ·
  <a href="#install">Install</a> ·
  <a href="docs/configuration.md">Settings</a> ·
  <a href="CONTRIBUTING.md">Contribute</a> ·
  <a href="https://github.com/overscanindustries/BatoplexCRT/security/advisories/new">Report a security issue</a>
</p>

| ![Home with a demo library](docs/images/home.png) | ![Movie details](docs/images/detail.png) |
|---|---|

Browse Plex with a controller. The 640×480 menus use thick lines and place text on even rows to reduce flicker.

## Features

This preview covers the upcoming **0.1.1** release. The public source still builds **0.1.0**.

### Movies and shows

- **Home** combines Continue Watching, Recently Added and Recently Played across servers.
- **Search** includes music and shared libraries. Your Plex Watchlist shows titles available on your servers.
- **Libraries** have a sortable poster grid, filters, recommendations, collections and categories.
- **Title pages** show ratings, cast, crew, trailers, extras and similar titles. You can play a show's theme music while you browse.
- **Playback** lets you skip intros and credits, jump to chapters and switch audio or subtitle tracks. Plex saves your progress.
- **Auto Play** includes an Up Next countdown and an optional “Still watching?” prompt. Rewind on Resume replays the last few seconds.
- **Video quality** options include direct play and 480p conversion on your server. Choose a bit rate or select Automatic.

### Channels, music and radio

- **[Channels](docs/configuration.md#channels)** play movies and shows from your library on a schedule. Build your own lineup or generate themed channels and marathons. Change channels from the on-screen guide.
- **Music** keeps playing while you browse. Play albums and library stations with ReplayGain, shuffle and repeat.
- **Queues and playlists** work with music and video. Play a selection next, change the order or create a playlist.
- **[Internet radio](docs/configuration.md#radio)** lets you search and preview stations before saving them. You can also load your own `radio.m3u`.
- **[Music visualizer](docs/configuration.md#visualizer)** includes four MilkDrop presets. You can add your own presets.

### Picture, sound and profiles

- **Screen setup** includes calibration, test patterns and a flicker filter. BatoplexCRT remembers Full Picture, Partial Zoom or Zoom to Fill for each movie or show.
- **Night Audio** reduces volume changes and makes dialogue clearer. The sleep timer can stop playback at the end of an episode or track.
- **Plex Home** supports profile PINs and automatic sign-in. Each profile has its own pinned libraries, playback settings and appearance.
- **Appearance** includes five themes, High Contrast and optional menu sounds in Hearth.
- **[Screen savers](docs/configuration.md#screen-saver)** include a customizable aquarium and a weather forecast with music. Preview all 11 and shuffle your favorites.

<details>
<summary>Episodes and Aquarium</summary>

| ![Episode selection](docs/images/episodes.png) | ![Aquarium screen saver](docs/images/aquarium.png) |
|---|---|

</details>

## Install

<img src="art/batoplex-cover.png" align="right" width="144" alt="BatoplexCRT cover in Ports">

You need **Batocera 43 on x86_64**, a Plex Media Server and a controller, keyboard or media remote.
Use 480i for a 4:3 screen. BatoplexCRT scales the picture for 576i. It does not support 240p.

The first public installer is pending. [Build from source](docs/install.md#build-from-source) or check [Releases](https://github.com/overscanindustries/BatoplexCRT/releases).

1. Follow the [installation guide](docs/install.md).
2. Open **Ports > Batoplex**.
3. Enter the code at [plex.tv/link](https://plex.tv/link).

The installer keeps files and settings under `/userdata`. Enable **Start on Boot** to open BatoplexCRT when Batocera starts.

<br clear="right">

<details>
<summary>Controller buttons</summary>

| Button | Browse | Playback |
|---|---|---|
| D-pad | Move | Left/Right −10 s / +30 s (hold to scrub). Up/Down opens the control bar |
| A | Select (hold for options) | Open the control bar. Press again to pause |
| B | Back (side panel on Home) | Stop (closes the control bar first) |
| X | Sort (library), episode details | Audio track |
| Y | Search (Home), filter (library, Watchlist), mark played | Subtitles |
| LB / RB | Previous / next tab, season, or library | |
| LT / RT | Previous / next letter (library) | Previous / next chapter |
| Menu | Options for the focused item, then Settings | Playback menu |
| Hotkey + Start | Exit | Stop |

In Now Playing, B goes back and the music keeps playing. LT/RT change the track, and Down
opens shuffle, repeat and the queue. Media keys on a remote or keyboard also control music.

</details>

<details>
<summary>Tested hardware</summary>

BatoplexCRT ran on Batocera 43.1 with a Radeon R9 380X at 641×480i and a 14-inch CRT with component video.
[Report your hardware](https://github.com/overscanindustries/BatoplexCRT/issues/new?template=hardware_report.yml).

</details>

<details>
<summary>Credits</summary>

- [240-MP](https://github.com/anthonycaccese/240-MP) by Anthony Caccese, whose Plex and mpv
  integration was the reference design for this project.
- [mpv](https://mpv.io), [pygame](https://www.pygame.org), and [Batocera](https://batocera.org).
- [projectM](https://github.com/projectM-visualizer/projectm) (LGPL-2.1) for the visualizer.
- [Barlow](https://github.com/jpt/barlow) fonts by The Barlow Project Authors (SIL OFL 1.1).
- [Noto Sans JP](https://github.com/notofonts/noto-cjk) (SIL OFL 1.1), a subset for the
  Digital Rain screen saver.

Much of the code is written with [Claude Code](https://claude.com/claude-code), Anthropic's
AI coding tool.

</details>

## License

MIT. The fonts are under the SIL OFL 1.1, and projectM is under the LGPL-2.1.

<sub>Not affiliated with Plex, Inc. or the Batocera project. Plex is a trademark of Plex, Inc.
The DVD Video logo is a trademark of DVD Format/Logo Licensing Corporation. See
[art/NOTICE.md](art/NOTICE.md).</sub>
