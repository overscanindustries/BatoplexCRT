# Configuration

## Settings

Open **Settings** from the side panel or the item menu.
Press Menu or hold A to open the item menu.
Press B to go back.

| Page | Controls |
|---|---|
| Playback | Skip Intro, Skip Credits, Auto Play, Show Up Next, Auto Play Countdown Time, Passout Protection, Rewind on Resume |
| Video & Audio | Home Streaming, Remote Streaming, Display Mode, Night Audio |
| Appearance | Theme, High Contrast, Menu Sounds for Hearth, Theme Music, Theme Music Volume |
| Screen Saver | Type, Start After, music behavior, customization and preview |
| TV Setup | Screen Calibration, Flicker Filter, Test Patterns |
| Account & System | Server information, user selection, automatic sign-in, Start on Boot, Sign Out |

Each profile keeps its own Playback and Appearance settings.
Turn on Auto Play to show the next episode settings and Passout Protection.
Display Mode sets the default for videos without an individual setting.

### Screen Calibration

Batoplex uses the full display by default. Menus keep text and controls away from the edges.
Use **TV Setup > Screen Calibration** if the television hides part of the picture or changes its shape.

1. Move the top-left corner with the directional pad until both lines are visible.
2. Press A to adjust the bottom-right corner.
3. Press A to see the subtitle sample. Press Up or Down to move it.
4. Press A to see the square. Press Left or Right until the circle looks round.
5. Press B to save and return.

Use the shoulder buttons to move between steps. Select **Menu > Reset** to restore the calibration defaults.
The playback controls temporarily raise low subtitles. Subtitles that form part of the video cannot move separately.

### Test Patterns

In Test Patterns, press Left or Right to change the pattern.
Press Up or Down to change the variant.
Press Menu for Flicker Filter and Show Pattern Info.

Automatically Sign In skips user selection and personal identification number (PIN) entry at startup.
Use it only on a trusted device. Batoplex requires another selection if Plex removes the saved profile.
On supported Batocera installations, Start on Boot asks before it replaces the current startup game.
Turning this option off does not restore the previous game.

## Side panel and More

Press B on Home to open the side panel. Press Up from Home to go directly to Settings.
Home and Search stay at the top. Now Playing appears during audio playback.
Your pins come next. Play Queue appears when the video queue contains items.
More and Settings stay at the bottom.

Each profile starts with up to three libraries from the primary server.
If there are more than three, Batoplex selects one library for each available type.
It prefers Movies, TV Shows and Music. Otherwise, it selects the first name in alphabetical order for each type.
You can remove all pins. Batoplex does not automatically pin new libraries.

Open **More** to see libraries by server.
**Other Sources** lists available destinations such as Watchlist, Channels, Playlists and Radio.
Press Menu on a destination or library to pin, unpin or move it.
**Channels & Radio** contains channel setup or management and Add Radio Stations.

Batoplex pins Watchlist once when it becomes available.
Playlists starts without a pin. Only the profile that first sets up Channels or Radio gets that pin automatically.
Other profiles can open the same channels and stations from More.

## Screen saver

Open **Settings > Screen Saver**. New installations use Aquarium after five minutes of inactivity.
An upgrade keeps the previous selection. Starfield replaces Polygons and Tunnel.
Shuffle removes retired selections. If the list contained only retired selections, Shuffle uses Starfield.

Press Left or Right on Type to change the selection.
Press A to open the list with a live preview. Press A to accept or B to cancel.
Start After has four choices. Select Off, 3 Minutes, 5 Minutes or 10 Minutes.
You can still change settings and use Preview Full Screen when the timer is off.

During Music selects Visualizer, Album Art or Screen Saver.
Weather has its own playlist. Shuffle uses the music setting of each selected saver.
Preview Full Screen shows the selected saver even during music playback.

### Aquarium

The planted tank contains two red shrimp, two blue shrimp and one mystery snail.
Select **Customize** to change these settings.

| Tank Style | Fish | Activity |
|---|---|---|
| Peaceful | A goldfish, an angelfish, a guppy and a cory catfish | Calm |
| Classic (default) | The four Peaceful fish plus a discus, a betta and a second guppy | Normal |
| Lively | The seven Classic fish plus five neon tetras and a pleco | Lively |

Lighting defaults to Day & Night. You can also select Daylight or Moonlight.
Feeding defaults to Normal. You can also select Off, Rarely or Often.
During a full screen preview, press Left or Right to see events such as feeding or a shrimp riding the snail.

Mixed, Reef and Freshwater settings now use Classic.
A previous custom population can show **Custom** until you select a tank style.
**Restore Defaults** asks for confirmation. It keeps During Music, Start After and the settings of other savers.

### Other screen savers

- **Bounce** shows posters from pinned libraries or a DVD Video logo. Change Color applies when a logo hits a wall.
- **Digital Rain** has controls for Color, Speed, Density, Text Size and Characters.
- **Library Art** shows artwork from pinned libraries, the clock and the title.
- **Flying Objects** shows toasters, televisions or both.
- **3D Maze**, **Fireplace**, **Night City**, **Pong** and **Starfield** have no additional controls.
- **Weather** shows a local forecast. Use Automatic or enter a postal code or city. You can select a music playlist.
- **Shuffle** changes every 5, 10 or 30 minutes. Select at least one saver. The default list excludes Library Art and Weather.

Automatic location uses the network address that plex.tv sees.
[Open-Meteo](https://open-meteo.com) receives your city or postal code when you save a location.
Forecast requests include coordinates rounded to two decimal places. They do not include a Plex token.

## Playback menu

Press Menu during playback:

- **Display Mode** changes the view for the current movie or series. Press A to select a mode.
  Select the device default to remove the saved choice for your profile.
  - **Full Picture** shows the complete frame.
  - **Partial Zoom** removes half the picture width that Zoom to Fill removes.
  - **Zoom to Fill** enlarges widescreen video to fill the calibrated area and crops the sides.

  All modes preserve the proportions of the picture and keep 4:3 video whole.
  Black bars in the video file remain part of the frame.
  The update from Screen Margins resets calibration and old display preferences. It preserves audio and subtitle selections.
- **Quality:** for this video only. With Automatic, Batoplex lowers the quality if a remote
  video keeps buffering.
- **Sleep Timer:** 15 to 90 minutes, or the end of the episode, video or track. The Now
  Playing menu has it too.

## Queue and playlists

Press Menu on a movie, episode, show, album, track or playlist for **Play Next**, **Add to
Queue** and **Add to Playlist**. While the video queue has items, **Play Queue** in the menu
and the side panel opens it. Press Menu on a playlist entry to move or remove it, and on a
playlist to rename or delete it. Smart playlists can only be played, and a shared server can
refuse changes.

Item menus use the same order on every screen: the play actions, Mark as Played, Watchlist,
Play Next, Add to Queue, Add to Playlist, Go to Show (or Album, Artist), Details, then the
rows of that screen.

## Server connections

Batoplex identifies itself as Batoplex. It looks for an encrypted connection to your Plex server.
The default settings permit unencrypted HTTP only on the same computer.

If an older server requires HTTP, set `allow_insecure_local` to `true` in `settings.json`.
Use this only on a trusted network. An unencrypted connection exposes the Plex token and media to network observers.
Batoplex still prefers HTTPS. It permits HTTP fallback only for private numeric addresses.
The same rule applies to `server_url`. A saved address that fails this check triggers a new server search.

## settings.json

A few options are only in the settings file:

- Batocera: `/userdata/system/batoplex/data/settings.json`
- Desktop: `~/.batoplex/settings.json`

Quit Batoplex before you edit it.

| Key | Default | What it does |
|---|---|---|
| `server_url` | `""` | Preferred address, for example `"https://media.example.org:32400"` |
| `allow_insecure_local` | `false` | Permit unencrypted local fallback |
| `hidden_libraries` | `[]` | Library ids to hide (on your own server) |
| `sub_scale` | `1.0` | Subtitle size |
| `mpv_extra` | `[]` | Extra mpv options, for example `["--hwdec=no"]` |

A library id is the number after `source=` in the address bar when you open the library in
Plex Web.

```json
{
  "hidden_libraries": [8]
}
```

## Channels

Open **More** > **Set Up Channels** > **Make Channels for Me**. Batoplex suggests up to 10 themed channels and two marathons.
Suggestions depend on English genre names and the size of your pinned libraries.
A movie theme needs 30 movies and 48 hours. A series theme needs five shows and 48 hours.
For a smaller library, select **Add a Channel** and choose the content yourself. You can turn on more channels under **Suggested**. A **Channels** row then shows in
the side panel.

To add one channel, open **More** > **Manage Channels** > **Add a Channel**, or press Menu in
the guide. Pick a channel under **Suggested**, or use **Choose What Plays** to pick a show,
genre, network, collection, playlist or library. In **Manage Channels**, press A on a channel
to rename, move, turn off or delete it. **Start Over** makes a new set.

To play different things at different times, choose **Schedule** on a channel and add a time
block. Pick what plays, and Batoplex suggests a start time and days. The schedule starts each
day at 4:00, so a block cannot start then.

Channels play like live TV, so you cannot seek.

| Button | Channels |
|---|---|
| Up / Down | Change channel |
| LB | Last channel |
| A | Info banner; again to pause |
| RB | Guide over the picture (A tunes, B closes, LT/RT change the page) |
| B | Close the banner, then go to the guide |

## Radio

To add internet radio, put your stations in `radio.m3u` in the same folder as
`settings.json`:

```
#EXTM3U
#EXTINF:-1,Station name
https://example.com/stream.aac
```

Open **More > Radio** to access these stations. Only `http` and `https` links work, up to 200
stations. A link with no `#EXTINF` name shows its host name.

To find stations on the TV, open **More** > **Add Radio Stations**, or the last row in
**Radio**. The list shows popular stations. Type two or more characters to search by name.
Press A to add or remove a station, and X to listen first. To remove a station from Radio,
press Menu on it and choose **Remove from Radio**.

The list comes from [radio-browser.info](https://www.radio-browser.info), and your search
text goes to that service. Batoplex adds each station to the end of `radio.m3u` and does not
change your other lines.

## Visualizer

Open it from Now Playing with Y or the last button in the row. Left/Right change the
preset, LT/RT change the track, A pauses, and B goes back while the music keeps playing. When the
screen saver starts during music, the visualizer shows instead (During Music).

To add your own presets, put `.milk` files and their textures in a `visualizer` folder next
to `settings.json`. Subfolders are fine. Batoplex mixes them with its built-in presets.
