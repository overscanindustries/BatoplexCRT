# Install and Remove

BatoplexCRT runs on **Batocera 43 (`x86_64`)**. It appears as **Batoplex** in **Ports** and keeps all of its files under `/userdata`. It never modifies `/boot`, `/usr`, `/etc`, the system overlay, or your CRT video mode settings.

You'll need SSH access to your Batocera PC (`root`; find or change the password in Batocera under **Main Menu > System Settings > Security**).

## Build from source

The standard **0.1.1 beta** installer includes the Ports artwork and the mpv spectrum visualizer.

From a clean checkout with Python 3.9+, run:

```sh
sh tools/build.sh
```

This creates the installer archive (`batoplex-<version>.tar.gz`) and its checksum (`batoplex-<version>.tar.gz.sha256`) in `dist/`.

## Verify the archive

Download `batoplex-0.1.1.tar.gz` and `batoplex-0.1.1.tar.gz.sha256` from [Releases](https://github.com/overscanindustries/BatoplexCRT/releases). Skip this step for a local build.

Open a terminal in the directory that contains both files. For a local build, use `dist/`. Replace `<version>` with `0.1.1` in each command.

```sh
# macOS
shasum -a 256 -c batoplex-<version>.tar.gz.sha256

# Linux
sha256sum -c batoplex-<version>.tar.gz.sha256
```

Stop if the check does not report `OK`.

## Install

1. Copy the verified archive to your Batocera PC:

   ```sh
   scp batoplex-<version>.tar.gz root@<batocera-ip>:/userdata/system/
   ```

2. SSH into Batocera, unpack the archive, and run the installer:

   ```sh
   cd /userdata/system
   tar xzf batoplex-<version>.tar.gz
   bash batoplex-<version>/install.sh
   rm -rf batoplex-<version> batoplex-<version>.tar.gz
   ```

   The installer verifies Python 3.9+, `pygame`, and `mpv`, installs the Ports entry and artwork, and refreshes the EmulationStation game list.

3. In EmulationStation, open **Ports > Batoplex**.
4. Visit [plex.tv/link](https://plex.tv/link) on a phone or computer and enter the code shown on screen.
5. If needed, press **Menu** and open **Settings > TV Setup > Screen Calibration** to fit the corners, subtitle height and size, and pixel shape to your CRT. Press **A** on the final step to save.
   - If the picture is off-center across all of Batocera, center it first with **CRT > Grid Tool** and **Geometry** in EmulationStation (Batocera CRT Script).

## Start on Boot

To launch straight into Batoplex when Batocera starts, enable **Settings > Account & System > Start on Boot** inside Batoplex. Exiting Batoplex returns you to EmulationStation.

You can also configure this manually in EmulationStation by opening the game menu on **Ports > Batoplex** and choosing **Launch this game at startup**.

### Optional: check your system first

`probe.sh` is read-only. It reports your Batocera version, Python, `pygame`, `mpv`, and active video output and mode. Pass an optional Plex server URL to test connectivity:

```sh
bash batoplex-<version>/probe.sh http://<plex-server>:32400 > /userdata/system/batoplex-probe.txt 2>&1
```

If you share output in a bug report, include only the relevant lines and remove addresses or personal details first.

## Ports artwork

Look for the cream television with a turquoise play symbol under **Ports > Batoplex**. The installer writes the 512 × 716 cover (image and thumbnail) and wide logo to `/userdata/roms/ports/images/` and updates `gamelist.xml`.

- If old artwork still appears, run **Update Games Lists** in EmulationStation.
- Uninstalling restores any previous artwork references unless you edited them afterward.

## Update

Exit Batoplex before you install an update. Install the new archive with the steps above.
The installer keeps your sign-in, settings, channels, and saved radio stations.

The installer checks each file before it replaces the previous version.
If an update stops during file replacement, run the verified installer again.
It uses the saved copies to restore the previous files before it retries the update.
Keep the hidden `.batoplex-update` record and `.batoplex-*` directories until recovery finishes.

The installer refuses to use an existing, nonempty application directory without a valid `INSTALLED` record.
If this occurs, copy the directory to a safe location before you move it out of the installation path.

## Remove

```sh
# Remove the app, settings, sign-in, and cache
bash /userdata/system/batoplex/uninstall.sh

# Remove the app only (keep settings and sign-in)
bash /userdata/system/batoplex/uninstall.sh --keep-data
```

The uninstaller keeps unrelated files outside the application data directory.
Full removal deletes the entire `data/` directory, including custom presets. Use `--keep-data` to keep that directory.

After a full removal, also remove the **Batoplex** device at [plex.tv/devices](https://plex.tv/devices).

## Files and security

| Path | Contents |
|---|---|
| `/userdata/system/batoplex/batoplex/` | Application files (Python) |
| `/userdata/system/batoplex/data/auth.json` | Plex sign-in token (`0600`) |
| `/userdata/system/batoplex/data/settings.json` | Screen calibration, flicker filter, and preferences ([configuration](https://github.com/overscanindustries/BatoplexCRT/blob/main/docs/configuration.md)) |
| `/userdata/system/batoplex/data/*.log` | App and launcher logs — review before sharing |
| `/userdata/roms/ports/Batoplex.sh` | Ports launcher script |
| `/userdata/roms/ports/Batoplex.sh.keys` | Maps **Hotkey + Start** to exit Batoplex |

`/userdata/system` is exposed on Batocera's `system` network share. Review your network share permissions before signing in and restrict access to trusted devices. [Report security issues privately](https://github.com/overscanindustries/BatoplexCRT/security/advisories/new).

## Visualizer

The beta uses the mpv audio spectrum. It requires `parec` to read the audio output.
An update removes the packaged projectM player and presets. It keeps your files in `data/visualizer/`.
See the [optional projectM build instructions](https://github.com/overscanindustries/BatoplexCRT/blob/main/native/THIRD-PARTY.md) to use your own presets.
