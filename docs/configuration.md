# Configuration

[Settings](#settings) · [Side panel & More](#side-panel-and-more) · [Screen saver](#screen-saver) · [Playback menu](#playback-menu) · [Videos in multiple files](#videos-in-multiple-files) · [Queue & playlists](#queue-and-playlists) · [Channels](#channels) · [Radio](#radio) · [Visualizer](#visualizer) · [Server connections](#server-connections) · [`settings.json`](#settingsjson)

## Settings

Open **Settings** from the side panel or from any item menu (**Menu** or hold **A**). Press **B** to go back.

| Page | Controls |
|---|---|
| **Playback** | Skip Intro, Skip Credits, Auto Play, Show Up Next, Auto Play Countdown, Passout Protection, Rewind on Resume |
| **Video & Audio** | Home Streaming, Remote Streaming, Display Mode, Subtitle Size, Night Audio |
| **Appearance** | Theme, Button Hints, Theme Music, Theme Music Volume |
| **Screen Saver** | Type, Customize, Start After, Preview Full Screen |
| **TV Setup** | Screen Calibration, Flicker Filter, Test Patterns |
| **Account & System** | Server, Switch User, Automatically Sign In, Start on Boot, Sign Out |

Each profile keeps its own **Playback** and **Appearance** settings (labeled in Settings when multiple Plex Home users exist). Turning on **Auto Play** reveals **Show Up Next** and **Auto Play Countdown**. **Display Mode** sets the default framing for videos that don't have a per-title choice.

### Button Hints

Use **Settings > Appearance > Button Hints** to show or hide optional button prompts throughout the app. Each profile starts with hints off. The setting does not change the controls.

Sign-in instructions, screen calibration steps, and confirmation buttons stay visible. Settings descriptions and playback status also stay visible.

### Screen Calibration

Batoplex uses the full display by default. Menus keep text and controls away from the edges.
Use **TV Setup > Screen Calibration** if the television hides part of the picture or changes its shape.

1. Move the top-left corner with the directional pad until both lines are visible.
2. Press A to adjust the bottom-right corner.
3. Press A to see the subtitle sample. Press Up or Down to move it, and Left or Right to adjust Subtitle Size (Small, Normal, Large).
4. Press A to see the square. Press Left or Right until the circle looks round.
5. Press A on step 4 to save and return (or press B to discard changes).

Use the shoulder buttons to move between steps. Select **Menu > Reset** to restore the calibration defaults.
The playback controls temporarily raise low subtitles. Subtitles that form part of the video cannot move separately.

### Test Patterns

In **TV Setup > Test Patterns**, press **Left** or **Right** to switch patterns and **Up** or **Down** to cycle variants. Press **A** to toggle pattern info, **Y** to preview **Flicker Filter** (`Off`, `Light`, `Normal`), or **Menu** for options.

### Account & System

- **Server** shows connection status and lets you select a different Home server.
  Select **Reconnect Servers** to retry connections to your Home server and other servers.
  If an item shows **Server offline**, reconnect its original server before you retry.
- **Automatically Sign In** skips profile selection and personal identification number (PIN) entry at startup for the last profile you used (confirming first if the profile has a PIN). Each profile has its own setting. Use this option only on a trusted television.
- **Sign Out** clears recent searches and disables automatic sign-in for all profiles on this device. The first update from a version without these protections also resets these two settings.
- If Batoplex cannot verify a new account, press **A** to retry. Offline access requires a stored profile that Plex previously identified as unprotected.
- If sign-out fails, check device storage and retry. To revoke access, remove Batoplex from [Plex devices](https://plex.tv/devices).
- **Start on Boot** (on supported Batocera installs) asks before replacing your current startup game. Turning it off later does not restore the previous startup game.

## Side panel and More

Press **Left** or **B** on Home to open the side panel (**B** closes a panel opened with **Left**, and asks to exit when opened with **B**).

- **Home** and **Search** stay at the top; **Now Playing** appears during audio playback.
- Your pinned sources come next, followed by **Video Queue** whenever the video queue has items.
- **More** and **Settings** stay at the bottom.

Each profile starts with up to three pinned libraries from your primary server (preferring Movies, TV Shows, and Music, or the first library alphabetically for each type). You can unpin everything; Batoplex never auto-pins new libraries later.

Open **More** to browse everything across your servers:

- **Libraries** grouped by server.
- **Other Sources** lists Watchlist, Channels, Playlists, and Radio as they become available.
- **Channels & Radio** opens channel setup/management and **Add Radio Stations**.

Press **Menu** (or **X** on a controller) on any library or source in **More** to pin, unpin, or reorder it. Watchlist pins itself once when first available; Playlists starts unpinned; and only the profile that first sets up Channels or Radio gets that pin automatically (other profiles can open them from **More**).

## Screen saver

Open **Settings > Screen Saver**. New installs default to **Aquarium** after 5 minutes of inactivity.

- Press **Left** / **Right** on **Type** to cycle savers, or press **A** for a list with live previews (**A** accepts, **B** cancels).
- **Start After** offers **Off**, **1 Minute**, **3 Minutes**, **5 Minutes**, **10 Minutes**, **15 Minutes**, or **30 Minutes**. You can still customize savers and use **Preview Full Screen** when the timer is off.
- When music plays, the automatic screen saver shows the **Visualizer**. If the visualizer is unavailable, Batoplex shows the selected screen saver.
- **Preview Full Screen** shows the selected screen saver while music plays.

| Screen Saver | Screen Saver Type |
|:---:|:---:|
| ![Aquarium with the default five-minute timer](images/screen-saver-settings.png) | ![All six screen savers and Shuffle](images/screen-saver-types.png) |

[See all six full-screen previews](../README.md#screen-savers).

### Changes after an update

Batoplex replaces **3D Maze**, **Fireplace**, **Flying Objects**, **Library Art**, and **Night City** with **Aquarium**.
**Shuffle** keeps your remaining selections. If none remain, it uses **Aquarium**.
To show library posters, select **Bounce > Customize > Show > Posters**.
The automatic visualizer replaces the **During Music** setting.

### Aquarium

The planted tank includes two red shrimp, two blue shrimp, and a mystery snail. Open **Customize** to adjust:

| Tank Style | Fish | Activity |
|---|---|---|
| **Peaceful** | Goldfish, angelfish, guppy, and cory catfish | Calm |
| **Classic** *(default)* | Peaceful fish plus a discus, betta, and second guppy | Normal |
| **Lively** | Classic fish plus five neon tetras and a pleco | Lively |

- **Lighting** defaults to **Day & Night** (or choose **Daylight** or **Moonlight**).
- **Feeding** defaults to **Normal** (or choose **Off**, **Rarely**, or **Often**).
- During **Preview Full Screen**, press **Left** or **Right** to trigger tank events such as feeding or a shrimp hitching a ride on the snail.
- **Restore Defaults** asks for confirmation and resets only Aquarium. It keeps **Start After** and the settings for other screen savers.

*(Upgrading from Mixed, Reef, or Freshwater switches to **Classic**; older custom populations display **Custom** until you pick a Tank Style.)*

### Bounce and Shuffle

| Bounce | Shuffle |
|:---:|:---:|
| ![Bounce shows DVD Video Logo with Classic style by default](images/bounce-settings.png) | ![Shuffle includes all screen savers except Weather by default](images/shuffle-settings.png) |

**Bounce** starts with one **DVD Video Logo** in the **Classic** style.
**Change Color** changes the logo color when it hits an edge.
Select **Customize > Show > Posters** to use posters from pinned libraries.
If you previously selected posters, select **Customize > Show > DVD Video Logo** to switch back.

**Shuffle** changes the screen saver every 5, 10, or 30 minutes.
Keep at least one screen saver on. Weather is off by default because it uses the network.

### Other screen savers

- **Digital Rain** — Controls for **Color**, **Speed**, **Density**, **Text Size**, and **Characters**.
- **Weather** — Local forecast using **Automatic** location or a manual **ZIP or City**, with regional conditions, a 36-hour forecast, an extended forecast and local radar.
- **Pong** and **Starfield** have no extra options.

### Weather

Weather shows ten pages in three minutes when city forecasts are available for a United States location.
Other locations and incomplete city forecasts use eight pages in two minutes.
Each page lasts 15 seconds except for the 45-second Travel Forecast.

1. **Current Conditions** shows the local report. An arrow shows the pressure trend when a local station reports it.
2. **Latest Observations** shows seven nearby cities in alphabetical order.
   After four seconds, the list scrolls to show up to six more cities. Short lists stay still.
3. **Regional Observations** shows temperatures and weather symbols on a map.
4. **Local Forecast** starts the forecast for the next 36 hours.
5. **Local Forecast** continues with the later periods.
6. **Extended Forecast** shows the next three days.
7. **Almanac** shows sunrise and sunset for two days and the next four moon phases.
   The bottom line shows normal and record temperatures when a nearby station supplies them for that date.
8. **Travel Forecast** scrolls through up to 24 cities. It shows low and high temperatures and a weather symbol for each city.
9. **Forecast for** the selected day shows regional highs and weather symbols on a map.
10. **Local Radar** uses the full screen.

The two city forecasts use today before local noon and tomorrow after local noon.
Both pages require at least 12 travel reports and three regional reports.

The clock shows local time. The bottom line scrolls from right to left across page changes.
It includes current readings, monthly precipitation, climate records and a labeled forecast.
Local Radar replaces the clock and the bottom line.

Batoplex uses a local station report when its city matches and the report is less than two hours old.
Open-Meteo supplies current conditions when no matching report is available.
The bottom line uses the pressure format from [December 1993](https://twcclassics.com/watch.php?file=asleep-the-snow-came-flyingb).
In Fahrenheit mode, the pressure reading is in inches of mercury. In Celsius mode, it is in millibars.
**R** means rising, **F** means falling and **S** means steady. A missing letter means the trend is unknown.
The trend uses the station's three-hour pressure change.
The monthly total and records require a local climate report for the current date.

The radar shows the newest image first. It plays up to six images three times and stops on the newest image. The time shows when the service generated each image.
When radar is unavailable, **Precipitation Forecast** shows hourly predictions on a grid.
**No Report Available** indicates missing data.

**Location and network requests**

- **Automatic** uses the network address that `plex.tv` sees. Batoplex saves the result for one day.
- When you save a manual location, Batoplex sends your city or ZIP code to Open-Meteo.
- Forecast and radar requests use coordinates rounded to two decimal places. Station requests specify the surrounding area.
- For United States locations, one request includes the coordinates of the travel cities and up to 12 regional cities.
- Climate requests use a station code. Moon phase requests use a date.
- These requests do not include your Plex token. Weather does not start or stop music.

**Sources and licenses**

- [Open-Meteo](https://open-meteo.com/) supplies forecasts and location search under [Creative Commons Attribution 4.0](https://creativecommons.org/licenses/by/4.0/).
  Batoplex summarizes hourly forecasts and interpolates precipitation values.
- The [Aviation Weather Center](https://aviationweather.gov/data/api/) supplies local and regional station reports.
  Batoplex calculates [wind chill](https://www.weather.gov/safety/cold-faqs) and [heat index](https://www.weather.gov/tbw/heatindex) when conditions apply.
- The [National Weather Service](https://api.weather.gov/products/types/CLI) supplies daily climate reports for United States stations.
- The [United States Naval Observatory](https://aa.usno.navy.mil/data/MoonPhases) supplies moon phases. Batoplex converts each event to the local date.
- [RainViewer](https://www.rainviewer.com/) supplies radar images. Batoplex changes the colors and resolution for television.
- The [map credits](../art/NOTICE.md) identify the sources for roads, borders, coastlines and cities.

## Playback menu

Press **Menu** during video playback:

- **Display Mode** changes the view for the current movie or series. Press A to select a mode.
  Select the device default to remove the saved choice for your profile.
  - **Full Picture** shows the complete frame.
  - **Partial Zoom** removes half the picture width that Zoom to Fill removes.
  - **Zoom to Fill** enlarges widescreen video to fill the calibrated area and crops the sides.

  All modes preserve the proportions of the picture and keep 4:3 video whole.
  Black bars in the video file remain part of the frame.
  The update from Screen Margins resets calibration and old display preferences. It preserves audio and subtitle selections.
- **Quality** — Applies to the current video only. On **Automatic**, Batoplex steps down quality if a remote stream keeps buffering.
- **Night Audio** — Toggle dialogue-boosted dynamic range compression live during playback.
- **Sleep Timer** — Stops playback after 15 to 90 minutes, or at the end of the episode, video, or track, with a 1-minute warning toast. Also available from the **Now Playing** menu.

## Videos in multiple files

If Plex groups several files as one title, Batoplex plays them in sequence.
You can seek across files and resume from a single position for the entire title.
Plex must supply a duration for each file.

Batoplex plays these files directly. **Automatic** uses the original files for these titles.
If you use a fixed streaming quality, change it before playback.

1. Open **Settings > Video & Audio**.
2. Select **Home Streaming** for a local server or **Remote Streaming** for a remote server.
3. Select **Original**.
4. Start the title again.

## Queue and playlists

Press **Menu** (or hold **A**) on a movie, episode, show, album, track, or playlist for **Add to Queue**, **Play Next**, and **Add to Playlist**. When the video queue has items, **Video Queue** appears in both the side panel and item menus. Music queues appear as **Play Queue** inside **Now Playing**.

Inside a playlist, open the menu on an entry to **Move** or **Remove from Playlist**, or on the action buttons to **Rename** or **Delete Playlist**. Smart playlists are read-only, and shared servers may refuse edits.

Item menus follow a consistent order across the app: playback actions, Mark as Played, Watchlist, Add to Queue, Play Next, Add to Playlist, Go to Show / Album / Artist, Details, and screen-specific rows (such as **Pin Library** / **Unpin Library** inside a library).

## Channels

Open **More > Channels & Radio > Set Up Channels > Make Channels for Me**. Batoplex suggests up to 10 themed channels and two marathons based on English genre tags and your pinned libraries (a movie theme needs at least 30 movies and 48 hours; a series theme needs 5 shows and 48 hours). You can toggle additional channels under **Suggested**, or choose **Add a Channel** directly for smaller libraries. Once saved, **Channels** appears in the side panel.

To customize your lineup, open **More > Channels & Radio > Manage Channels** (or press **Menu** in the guide):

- **Add a Channel** lets you pick a suggestion or use **Choose What Plays** for any show, genre, network, collection, playlist, or library.
- Press **A** on a channel to **Rename**, **Change Number**, **Play Order**, **Change Source**, edit its **Schedule**, **Move**, **Turn Off**, or **Delete Channel**.
- **Schedule** lets you add time blocks that play different content at different hours or days. Each broadcast day starts at **4:00 AM**, so blocks cannot start at 4:00 AM.
- **Start Over** resets all channels (after confirmation) and runs **Make Channels for Me** again.

**Play Order** appears when the source supports more than one order.

| Source | Choices |
|---|---|
| Show, playlist, or collection | **In Order** or **Shuffle** |
| Series library, series genre, or network | **Show Runs** or **Shuffle** |
| Movie library or movie genre | **Shuffle** only |

Channels follow a live schedule. You cannot seek.
When the server converts a channel stream, you cannot change its audio or subtitles.
Press **Menu** while watching for **Mini-Guide**, **Full Guide**, **Catch Up to Live** (when paused), and **Last Channel**.

| Button | Channels |
|---|---|
| **Up / Down** | Change channel |
| **LB** | Last channel (or **Jump to Now** in the Guide) |
| **A** | Show info banner; press again to pause |
| **RB** | Mini-Guide over picture (**A** tunes, **B** closes, **LT/RT** page) |
| **B** | Close banner, then return to guide |

## Radio

To find stations right on the TV, open **More > Channels & Radio > Add Radio Stations** (or the last row inside **Radio**). The screen starts with popular stations; type two or more characters to search by name. Press **A** to add or remove a station, and **X** (or **Menu > Play**) to preview it first. To remove a saved station later, open **Menu > Remove from Radio**.

Directory listings come from [radio-browser.info](https://www.radio-browser.info), which receives your search text. Added stations are appended to `radio.m3u` without disturbing your existing entries.

You can also edit `radio.m3u` directly in the same folder as `settings.json` (up to 200 `http`/`https` stations; entries without `#EXTINF` show their host name):

```m3u
#EXTM3U
#EXTINF:-1,Station Name
https://example.com/stream.aac
```

## Visualizer

Press **Y** on **Now Playing** to open the audio spectrum. Press **LT/RT** to change tracks. Press **A** to pause or resume. Press **B** or **Y** to return while the music continues.

The idle timer starts the spectrum while music or radio plays.
Press a direction button to return to the previous screen.
If you pause playback or the spectrum is unavailable, the selected screen saver takes its place.
The spectrum requires `parec`. The standard installer excludes projectM and MilkDrop presets.

## Server connections

Batoplex identifies itself as **Batoplex** and prefers encrypted HTTPS connections to your Plex server. By default, plain HTTP is allowed only for loopback addresses on the same machine.

If an older LAN server requires plain HTTP, set `allow_insecure_local` to `true` in `settings.json`. Only do this on a trusted network — unencrypted HTTP exposes your Plex token and traffic on the LAN. Batoplex still prefers HTTPS and allows HTTP fallback only for private IP addresses (including `server_url`).

## settings.json

A few advanced options live only in `settings.json`:

- **Batocera:** `/userdata/system/batoplex/data/settings.json`
- **Desktop:** `~/.batoplex/settings.json`

Quit Batoplex before editing the file manually.

| Key | Default | What it does |
|---|---|---|
| `server_url` | `""` | Preferred server URL, e.g. `"https://media.example.org:32400"` |
| `allow_insecure_local` | `false` | Allow plain HTTP fallback on private LAN IPs |
| `hidden_libraries` | `[]` | Library section IDs to hide on your own server |
| `sub_scale` | `1.0` | Subtitle size multiplier (also configurable in **Video & Audio > Subtitle Size** and **Screen Calibration**) |
| `mpv_extra` | `[]` | Extra `mpv` flags, e.g. `["--hwdec=no"]` |

Find a library ID after `source=` in the Plex Web address bar when viewing that library:

```json
{
  "hidden_libraries": [8]
}
```
