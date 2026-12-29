# Install and remove

BatoplexCRT runs on Batocera 43 (x86_64). It appears as **Batoplex** in Ports and saves its files in `/userdata`.
It does not touch `/boot`, `/usr`, `/etc`, the overlay, or your video mode settings.

You need SSH access to the Batocera PC (user `root`; the password is in
**Main Menu > System Settings > Security**).

## Build from source

The public source builds version 0.1.0. The new Ports artwork and four visualizer presets arrive in 0.1.1.

Use a clean checkout with Docker and Python 3.9 or later. Run this command from the repository root.

```sh
sh tools/build.sh
```

Find the installer and its matching `.sha256` file in `dist/`.

## Get and check the installer

Use the two files from your build. When a [release](https://github.com/overscanindustries/BatoplexCRT/releases) is available, you can download both files instead.
Run this check in the download directory on your computer. Replace `<version>` with the release number.

```sh
shasum -a 256 -c batoplex-<version>.tar.gz.sha256
```

On Linux, you can use `sha256sum -c` instead. Stop if the result is not `OK`.

## Install

1. Check the installer as specified above.
2. Copy it to the Batocera PC:

   ```sh
   scp batoplex-<version>.tar.gz root@<batocera-ip>:/userdata/system/
   ```

3. On the Batocera PC, unpack it and run the installer:

   ```sh
   cd /userdata/system
   tar xzf batoplex-<version>.tar.gz
   bash batoplex-<version>/install.sh
   rm -rf batoplex-<version> batoplex-<version>.tar.gz
   ```

   The installer checks for Python 3.9+, pygame, and mpv, then refreshes the game list.

4. In EmulationStation, open **Ports > Batoplex**.
5. Go to [plex.tv/link](https://plex.tv/link) on a phone or computer and enter the code shown
   on screen.
6. Press Menu, choose **Settings** > **TV Setup** > **Screen Margins**, and move each edge until it
   just shows on your TV. Video, menus and subtitles then stay inside the edges.
   If the picture sits off-centre on every TV, centre it first with **CRT > Grid Tool** and
   **Geometry** in EmulationStation (Batocera CRT Script).

To start Batoplex when the system starts, open the game menu on **Ports > Batoplex** and
choose **Launch this game at startup**. Exit returns you to EmulationStation.

### Optional: check the system first

`probe.sh` is read-only. It reports the Batocera version, Python, pygame, mpv, the video
output and mode. An optional server address lets you check connectivity.

```sh
bash batoplex-<version>/probe.sh http://<plex-server>:32400 > /userdata/system/batoplex-probe.txt 2>&1
```

Copy only relevant lines into a report. Remove addresses and personal information first.

## Ports artwork

Look for the cream television with a turquoise play symbol in **Ports > Batoplex**.
The installer uses the 512 × 716 cover for the image and thumbnail. Some themes show the wide logo instead.
The installer saves both files in `/userdata/roms/ports/images/` and updates `gamelist.xml`.
If the old artwork remains visible, update the game lists in EmulationStation.
Removal restores the previous artwork references unless you changed them after installation.

## Update

Install the new version the same way. Your settings and sign-in are kept.

## Remove

```sh
bash /userdata/system/batoplex/uninstall.sh              # removes the app, settings, sign-in, and cache
bash /userdata/system/batoplex/uninstall.sh --keep-data  # keeps settings and sign-in
```

After a full removal, also remove the **Batoplex** device at
[plex.tv/devices](https://plex.tv/devices).

## Files

| Path | Contents |
|---|---|
| `/userdata/system/batoplex/batoplex/` | The app (Python) |
| `/userdata/system/batoplex/data/auth.json` | Plex sign-in token, mode 0600 |
| `/userdata/system/batoplex/data/settings.json` | Screen margins, flicker filter, and other settings ([configuration](https://github.com/overscanindustries/BatoplexCRT/blob/main/docs/configuration.md)) |
| `/userdata/system/batoplex/data/*.log` | App and launcher logs, review before sharing |
| `/userdata/roms/ports/Batoplex.sh` | The Ports launcher |
| `/userdata/roms/ports/Batoplex.sh.keys` | Hotkey + Start exits Batoplex |

`/userdata/system` is visible on the Batocera `system` network share. Check the share permissions before you sign in.
Restrict access to trusted users. [Report security problems privately](https://github.com/overscanindustries/BatoplexCRT/security/advisories/new).

## Visualizer

The visualizer uses [projectM](https://github.com/projectM-visualizer/projectm) (LGPL-2.1)
and four original presets. Each release attaches the projectM source. See
[native/THIRD-PARTY.md](https://github.com/overscanindustries/BatoplexCRT/blob/main/native/THIRD-PARTY.md). If the visualizer cannot start, Batoplex
shows a simple spectrum instead. The visualizer runs on x86_64 only. Other CPUs get the
spectrum.
