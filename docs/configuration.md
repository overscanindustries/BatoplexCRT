# Configuration

[Settings](#settings) · [Side panel & More](#side-panel-and-more) · [Screen calibration & test patterns](#screen-calibration-and-test-patterns) · [Playback](#playback) · [Channels](#channels) · [Radio](#radio) · [Screen savers & Weather](#screen-savers-and-weather) · [Visualizer](#visualizer) · [Server connections](#server-connections) · [`settings.json`](#settingsjson)

## Settings

Open **Settings** from the side panel or any item menu (**Start / Menu** or hold **A**). Every option displays a short help line on screen.

| Page | Options |
|---|---|
| **Playback** | Skip Intro, Skip Credits, Auto Play, Show Up Next, Auto Play Countdown, Passout Protection, Rewind on Resume |
| **Video & Audio** | Home Streaming, Remote Streaming, Display Mode, Subtitle Size, Night Audio |
| **Appearance** | Theme, Button Hints, Title Logos, 4:3 Only, Theme Music, Theme Music Volume |
| **Screen Saver** | Type, Customize, Start After, Preview Full Screen |
| **TV Setup** | Screen Calibration, Flicker Filter, Test Patterns |
| **Account & System** | Server, Switch User, Automatically Sign In, Start on Boot, Sign Out |

Each Plex Home profile keeps its own **Playback**, **Appearance**, **Automatically Sign In**, and pinned library settings.

- **Server** shows connected/offline servers, lets you change your Home server, and includes **Reconnect Servers**.
- **Automatically Sign In** skips profile selection and PIN entry at startup for the last used profile (use only on a trusted TV).
- **Sign Out** clears recent searches and disables automatic sign-in for all profiles on the device. To revoke access remotely, remove Batoplex at [plex.tv/devices](https://plex.tv/devices).

### Browsing

Home shows part of the next row when space permits. Press **Down** to select that row.
The **Library** and **Collections** tabs show four video posters per row.
Press **LB** or **RB** to change tabs.

- **Title Logos** is on by default. Home, Details, Episodes and the pause screen use transparent title artwork from Plex. BatoplexCRT shows the title as text if the logo is missing, too small or too dark.
- **4:3 Only** is off by default. Turn it on to filter Home, video libraries, Search, Watchlist and episode lists. The first load can take longer while BatoplexCRT checks the aspect ratios. A show stays visible if at least one episode matches. The filter excludes videos with unknown ratios. It does not change channels, saved playlists, automatic playback order or video scaling.
- **Continue Watching** shows episode names and the time left. Select a title on Home. Open its menu. Select **Remove from Continue Watching** to remove it from that Plex server's list. This action does not mark the title as played.

## Episodes

Press **Left** or **Right** to select an episode. Press **A** to play or resume it.
Press **Up** to select a season. Press **Up** again to select the show title. Press **A** for show details.
Press **Down** from an episode to open its menu. Press **X** for episode details. Press **Y** to change the played status.

## Search

Press **Right** at the right edge of the keyboard to select results or recent searches.
Press **Left** on the first result to return to the keyboard.
Press **Up** or **Down** to change groups.
Press **X** to delete a character. Press **Y** to insert a space.
Press **LB** or **RB** to switch between letters and symbols.

## Side panel and More

Press **Left** or **B** on Home to open the side panel (**Home**, **Search**, **Now Playing** while audio plays, your pinned sources, **Video Queue** when non-empty, **More**, and **Settings**).

If Plex Home has multiple users, select your profile above **Home** to switch users.

Each profile starts with up to three pinned libraries from your primary server (preferring Movies, TV Shows, and Music). Open **More** to browse every server and source, set up Channels or Radio, or press **Start / Menu** (or **X**) on any row to pin, unpin, or reorder it.

## Screen calibration and test patterns

### Screen Calibration

Open **Settings > TV Setup > Screen Calibration** if your TV crops or stretches the picture. The on-screen guide steps through top-left and bottom-right overscan corners, subtitle height/size, and pixel aspect ratio (use **LB / RB** to jump between steps, **Menu > Reset** to restore defaults).

Playback controls temporarily raise low subtitles; burned-in subtitles cannot be repositioned.

### Test Patterns

Open **Settings > TV Setup > Test Patterns** to pick from nine CRT patterns grouped under **Geometry**, **Levels**, **Color**, and **Detail** (including **Fine Detail** with live `Off` / `Light` / `Normal` Flicker Filter preview). Press **A** inside any pattern for on-screen setup guidance, and **Left / Right** to switch options in **Color Purity** and **Fine Detail**.

Press **B** to close the instructions. Press **B** again to return to the selected test.
**Color Purity** cycles through white, red, green and blue. Only **Fine Detail** previews the filter.
The preview starts with **Off** and leaves saved settings and video playback unchanged.

The patterns follow the [240p Test Suite](https://junkerhq.net/xrgb/index.php?title=240p_test_suite#Test_Patterns) and use the current display mode.
Some televisions crop the red boxes in **Classic Grid**. Compare opposite edges to check centering.

## Playback

Hold **Left** or **Right** to move through a video. A preview appears above the time bar if the Plex server has preview images for the file. Release the button to play from the selected time.

Press **Start / Menu** during video playback for:

- **Display Mode** (saved per movie or show; select the device default to clear):
  - **Full Picture** — Entire frame, letterboxed as needed.
  - **Partial Zoom** — Crops half the horizontal width that Zoom to Fill removes.
  - **Zoom to Fill** — Enlarges widescreen video to fill the calibrated 4:3 area.
  All modes keep 4:3 video whole without stretching. Hardcoded black bars remain part of the video frame.
- **Quality** — Per-video override. On **Automatic**, BatoplexCRT steps down quality if a remote stream keeps buffering.
- **Night Audio** — Toggle dialogue-boosted dynamic range compression live.
- **Sleep Timer** — Stop playback after 15–90 minutes or at the end of the current episode, video, or track (with a 1-minute warning). Also available from **Now Playing**.

### Multi-part videos

When Plex groups multiple files into one title (each with a reported duration), BatoplexCRT plays, seeks, and resumes across them as one video via direct play. **Automatic** uses direct play automatically; if you use a fixed streaming quality, set **Home Streaming** or **Remote Streaming** to **Original** first.

### Queues and playlists

Open an item menu (**Start / Menu** or hold **A**) on any movie, episode, show, album, track, or playlist for **Add to Queue**, **Play Next**, and **Add to Playlist**. Inside a playlist, open the menu to reorder, remove entries, rename, or delete (smart playlists are read-only, and shared servers may block edits).

## Channels

Open **More > Channels & Radio > Set Up Channels > Make Channels for Me** to auto-generate up to 10 themed channels and 2 marathons from your pinned libraries (based on English genre tags), toggle extras under **Suggested**, or choose **Add a Channel** directly for smaller libraries.

Open **More > Channels & Radio > Manage Channels** (or press **Start / Menu** in the guide) to:

- Add channels from any show, genre, network, collection, playlist, or library.
- Rename, renumber, reorder, toggle, delete, or change a channel's source and **Play Order**.
- Build custom **Schedule** time blocks by hour and day. Broadcast days start at **4:00 AM**, so blocks cannot start at 4:00 AM.
- Run **Start Over** to reset all channels and re-run automatic curation.

| Source | Play Order options |
|---|---|
| Show, playlist, or collection | **In Order** or **Shuffle** |
| Series library, series genre, or network | **Show Runs** or **Shuffle** |
| Movie library or movie genre | **Shuffle** only |

Channels follow a live schedule (no seeking). When Plex transcodes a channel stream, audio and subtitle tracks cannot be switched mid-stream.

## Radio

Open **More > Channels & Radio > Add Radio Stations** to browse popular stations or search by name (2+ characters). Press **A** to add or remove a station, and **X** (or **Menu > Play**) to preview. Searches are sent to [radio-browser.info](https://www.radio-browser.info), and saved stations are appended to `radio.m3u`.

You can also edit `radio.m3u` directly next to `settings.json` (up to 200 `http`/`https` streams):

```m3u
#EXTM3U
#EXTINF:-1,Station Name
https://example.com/stream.aac
```

## Screen savers and Weather

Open **Settings > Screen Saver** to pick a type (**Aquarium**, **Bounce**, **Digital Rain**, **Pong**, **Starfield**, **Weather**, or **Shuffle**), customize options, set the idle timer (`Off` or `1`–`30` minutes), or preview full screen.

- **Aquarium:** Choose **Peaceful**, **Classic**, or **Lively** tank style, **Lighting** (`Day & Night`, `Daylight`, `Moonlight`), and **Feeding**. During **Preview Full Screen**, press **Left** or **Right** to trigger tank events (such as feeding).
- **Bounce:** Show the **DVD Video Logo** (with color changes on edge hits) or posters from pinned libraries.
- **Digital Rain:** Customize **Color**, **Speed**, **Density**, **Text Size**, and **Characters** (Katakana, Latin, Binary).
- **Shuffle:** Rotates selected savers every 5, 10, or 30 minutes (**Weather** is off by default because it uses the network).

### Weather

Configure **Location** (**Automatic** or manual **ZIP or City**) and **Units** (`Automatic`, `°F`, `°C`).

**Network & privacy:** **Automatic** location resolves the IP address seen by `plex.tv` (cached 24 hours); manual locations are queried via Open-Meteo. Forecast and radar requests use coordinates rounded to two decimal places and never include your Plex token. Weather does not start or stop music.

**Data providers:**
- [Open-Meteo](https://open-meteo.com/) — forecasts and location search ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)).
- [Aviation Weather Center](https://aviationweather.gov/data/api/) — local and regional station observations.
- [National Weather Service](https://api.weather.gov/products/types/CLI) — U.S. daily climate reports.
- [U.S. Naval Observatory](https://aa.usno.navy.mil/data/MoonPhases) — moon phases.
- [RainViewer](https://www.rainviewer.com/) — radar imagery.
- Offline map credits: [art/NOTICE.md](../art/NOTICE.md).

## Visualizer

Press **Y** on **Now Playing** to open the visualizer. The standard installer uses `mpv` to show the audio spectrum. The [projectM build](../native/THIRD-PARTY.md#build-for-local-use) includes [12 MilkDrop presets](../native/presets).

| Button | Action |
|---|---|
| **Left / Right** | Previous or next MilkDrop preset |
| **X** | Lock current preset or resume automatic cycling |
| **LT / RT** | Previous or next track |
| **A** | Pause or resume playback |
| **B** or **Y** | Return to **Now Playing** without stopping audio |

To add MilkDrop presets, copy your `.milk` files and textures to `/userdata/system/batoplex/data/visualizer/`. BatoplexCRT uses these presets along with the 12 included presets.

When the idle timer expires during music or radio playback, BatoplexCRT opens the visualizer. If playback is paused or the visualizer cannot start, BatoplexCRT uses your selected screen saver.

## Server connections

BatoplexCRT prefers HTTPS connections to your Plex server and allows plain HTTP only on loopback addresses by default.

If an older LAN server requires plain HTTP, set `"allow_insecure_local": true` in `settings.json` (private LAN IPs only — use only on a trusted network, since plain HTTP exposes your Plex token and traffic on the LAN).

## `settings.json`

Quit BatoplexCRT before editing manually:

- **Batocera:** `/userdata/system/batoplex/data/settings.json`
- **Desktop:** `~/.batoplex/settings.json`

| Key | Default | Description |
|---|---|---|
| `server_url` | `""` | Preferred server URL, e.g. `"https://media.example.org:32400"` |
| `allow_insecure_local` | `false` | Allow plain HTTP fallback on private LAN IPs |
| `hidden_libraries` | `[]` | Library section IDs to hide on your own server |
| `sub_scale` | `1.0` | Subtitle size multiplier (also in **Video & Audio > Subtitle Size**) |
| `mpv_extra` | `[]` | Extra `mpv` flags, e.g. `["--hwdec=no"]` |

Find a library's section ID after `source=` in the Plex Web address bar:

```json
{
  "hidden_libraries": [8]
}
```
