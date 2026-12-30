# Configuration

[Settings](#settings) · [Side panel & More](#side-panel-and-more) · [Screen saver](#screen-saver) · [Playback menu](#playback-menu) · [Queue & playlists](#queue-and-playlists) · [Channels](#channels) · [Radio](#radio) · [Visualizer](#visualizer) · [Server connections](#server-connections) · [`settings.json`](#settingsjson)

## Settings

Open **Settings** from the side panel or from any item menu (**Menu** or hold **A**). Press **B** to go back.

| Page | Controls |
|---|---|
| **Playback** | Skip Intro, Skip Credits, Auto Play, Show Up Next, Auto Play Countdown, Passout Protection, Rewind on Resume |
| **Video & Audio** | Home Streaming, Remote Streaming, Display Mode, Subtitle Size, Night Audio |
| **Appearance** | Theme, Button Hints, Theme Music, Theme Music Volume |
| **Screen Saver** | Type, Start After, During Music, Customize, Preview Full Screen |
| **TV Setup** | Screen Calibration, Flicker Filter, Test Patterns |
| **Account & System** | Server, Switch User, Automatically Sign In, Start on Boot, Sign Out |

Each profile keeps its own **Playback** and **Appearance** settings (labeled in Settings when multiple Plex Home users exist). Turning on **Auto Play** reveals **Show Up Next** and **Auto Play Countdown**. **Display Mode** sets the default framing for videos that don't have a per-title choice.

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

- **Server** opens the server list where you can check connection status, switch your Home server, or reconnect all servers.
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
- **During Music** is a global setting choosing **Visualizer**, **Album Art**, or **Screen Saver** across all savers including **Shuffle**. **Weather** plays its own selected playlist. **Preview Full Screen** always shows the selected saver even while music is playing.

> Upgrading from an earlier version keeps your previous screen saver. **Starfield** replaces the retired Polygons and Tunnel savers (and replaces them in Shuffle if nothing else was selected).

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
- **Restore Defaults** asks for confirmation and resets only Aquarium (keeping **Start After**, **During Music**, and other savers intact).

*(Upgrading from Mixed, Reef, or Freshwater switches to **Classic**; older custom populations display **Custom** until you pick a Tank Style.)*

### Other screen savers

- **Bounce** — Posters from pinned libraries or a DVD Video logo; **Change Color** tints the logo on wall bounces.
- **Digital Rain** — Controls for **Color**, **Speed**, **Density**, **Text Size**, and **Characters**.
- **Library Art** — Rotating artwork from pinned libraries with the clock and title.
- **Flying Objects** — Toasters, TVs, or both.
- **Weather** — Local forecast using **Automatic** location or a manual **City or ZIP**, with an optional music playlist.
- **Shuffle** — Rotates savers every 5, 10, or 30 minutes (at least one saver must stay on; Library Art and Weather are off by default).
- **3D Maze**, **Fireplace**, **Night City**, **Pong**, and **Starfield** — Ready out of the box with no extra options.

**Weather privacy:** **Automatic** location uses the network address seen by `plex.tv`. Saving a manual location sends your city or ZIP to [Open-Meteo](https://open-meteo.com). Forecast requests send coordinates rounded to two decimal places and never include a Plex token.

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

Channels behave like live TV, so seeking is disabled. Press **Menu** while watching for **Mini-Guide**, **Full Guide**, **Catch Up to Live** (when paused), and **Last Channel**.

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

Open the visualizer from **Now Playing** by pressing **Y** or selecting the last button in the bar. Press **Left/Right** to switch presets (displaying the preset name), **X** to lock/unlock automatic preset rotation, **LT/RT** to change tracks, **A** to pause, and **B** to return while music keeps playing. When **During Music** is set to **Visualizer**, it launches automatically when the screen saver triggers during audio playback.

Batoplex limits the average brightness of each preset frame to 60%. Individual highlights can stay brighter. The limit applies to built-in and custom presets.

To add your own presets, place `.milk` files and any textures in a `visualizer/` folder next to `settings.json` (subfolders are supported). Batoplex mixes them in with the 12 built-in presets.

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
