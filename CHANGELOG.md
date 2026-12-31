# BatoplexCRT release notes

## 1.0 beta (v1.0.0)

BatoplexCRT brings Plex to 4:3 televisions on Batocera 43 for x86_64.
It draws the interface at 640 × 480 for 480i output and scales it for 576i.
It does not support 240p.

### Install or update

Download `batoplex-1.0.0.tar.gz` and `batoplex-1.0.0.tar.gz.sha256` from [Releases](https://github.com/overscanindustries/BatoplexCRT/releases).
[Verify the archive](docs/install.md#verify-the-archive) before installation.
For an update, exit Batoplex first. Keep a private backup of your data.
The [installer](docs/install.md#update) keeps your sign-in, settings, channels, and radio stations.

### Playback and browsing

- Play videos that Plex stores in several files. Seek and resume across files using one progress bar.
  Each file needs a duration. Use [original quality](docs/configuration.md#videos-in-multiple-files) for these titles.
- Reconnect the Home server and shared servers from **Settings > Account & System > Server**.
  Episodes and albums keep their original server when you switch the Home server.
- Watchlist checks all result pages for matches. The letter index follows the title order.
- Music queues keep repeated tracks separate when you switch shuffle on or off.
- [Channels](docs/configuration.md#channels) offers playback orders that match each source.
  You cannot change audio or subtitles while the server converts a channel stream.
- Disconnecting one controller keeps the other controllers active.

### Display and sound

- Turn on **Settings > Appearance > Button Hints** to see optional controls.
  Each profile starts with hints off. Sign-in and calibration instructions stay visible.
- Choose **Aquarium**, **Bounce**, **Digital Rain**, **Pong**, **Starfield**, or **Weather**.
  [Shuffle keeps supported choices](docs/configuration.md#changes-after-an-update). Aquarium replaces retired screen savers.
- [Weather](docs/configuration.md#weather) shows local conditions, regional maps, forecasts, and radar when data is available.
- The idle timer starts the mpv spectrum during music or radio playback.
  The spectrum requires `parec`. The selected screen saver appears if the spectrum is unavailable.

### Installer changes

- The standard installer excludes projectM, MilkDrop presets, and experimental AirPlay support.
  Updates keep personal files in `data/visualizer/`. See the [optional projectM build](native/THIRD-PARTY.md).
- [Recovery after an interrupted update](docs/install.md#interrupted-updates) stops if a file has changed since installation.
