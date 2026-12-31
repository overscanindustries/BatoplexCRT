# Install BatoplexCRT

> **Before you install:** Batocera's own menu must already display correctly on your CRT. BatoplexCRT does not create the CRT signal.

BatoplexCRT needs Batocera 43 on an `x86_64` PC with analog video output. HDMI and Raspberry Pi are not supported. See [Hardware](https://github.com/overscanindustries/BatoplexCRT#hardware) for details. Everything installs under `/userdata` and leaves your system overlay and video modes unchanged.

You need a Plex Media Server and SSH access to Batocera as `root` (find the password in Batocera under **Main Menu > System Settings > Security**). Restrict Batocera's `system` network share to trusted devices before signing in.

## Install

1. Download `batoplex-1.1.0.tar.gz` and `batoplex-1.1.0.tar.gz.sha256` from **Assets** on [Releases](https://github.com/overscanindustries/BatoplexCRT/releases) (or [build from source](#build-from-source)).
2. Verify the archive checksum on your computer:

   ```sh
   # macOS
   shasum -a 256 -c batoplex-1.1.0.tar.gz.sha256

   # Linux
   sha256sum -c batoplex-1.1.0.tar.gz.sha256
   ```

3. Exit BatoplexCRT if it is running, then copy the archive to Batocera (replace `batocera.local` with your Batocera IP if needed):

   ```sh
   scp batoplex-1.1.0.tar.gz root@batocera.local:/userdata/system/
   ```

4. SSH into Batocera, unpack, and run the installer:

   ```sh
   ssh root@batocera.local
   cd /userdata/system && tar xzf batoplex-1.1.0.tar.gz
   bash /userdata/system/batoplex-1.1.0/install.sh
   ```

   Requires Python 3.9+ and `pygame` (shipped with Batocera 43), `mpv` for playback, and `parec` for the audio visualizer.

5. Open **Ports > BatoplexCRT** in EmulationStation and enter the code shown on screen at [plex.tv/link](https://plex.tv/link).
6. If overscan clips the picture, adjust **Settings > TV Setup > Screen Calibration** (see [Configuration](https://github.com/overscanindustries/BatoplexCRT/blob/main/docs/configuration.md#screen-calibration)).

Once installed, you can delete `/userdata/system/batoplex-1.1.0/` and the `.tar.gz` archive. Keep `/userdata/system/batoplex/`.

## Update

Exit BatoplexCRT, back up `/userdata/system/batoplex/data/` if desired, and run the [Install](#install) steps with the new release archive. Your sign-in, settings, channels, and radio stations are preserved.

If an update is interrupted, run `install.sh` again — it automatically rolls back and retries.

## Start on Boot

Enable **Settings > Account & System > Start on Boot** to launch BatoplexCRT when Batocera starts (or set **Launch this game at startup** from EmulationStation's game menu for **Ports > BatoplexCRT**). Turning it off later does not restore a previously configured startup game.

## Remove

Exit BatoplexCRT and run one of the following on Batocera:

```sh
# Keep your sign-in, settings, channels, and radio stations
bash /userdata/system/batoplex/uninstall.sh --keep-data

# Delete the application and all saved data
bash /userdata/system/batoplex/uninstall.sh
```

After a full removal, also remove **Batoplex** from [plex.tv/devices](https://plex.tv/devices).

## Installed files

| Path | Contents |
|---|---|
| `/userdata/system/batoplex/` | Application files, `VERSION`, and `uninstall.sh` |
| `/userdata/system/batoplex/data/auth.json` | Plex sign-in tokens (mode `0600`) |
| `/userdata/system/batoplex/data/settings.json` | [Settings](https://github.com/overscanindustries/BatoplexCRT/blob/main/docs/configuration.md) and calibration |
| `/userdata/system/batoplex/data/*.log` | Application and launcher logs |
| `/userdata/roms/ports/Batoplex.sh` | EmulationStation Ports launcher |
| `/userdata/roms/ports/Batoplex.sh.keys` | **Hotkey + Start** exit mapping |

Keep `/userdata/system/batoplex/data/` private. Report security issues privately via [GitHub Security Advisories](https://github.com/overscanindustries/BatoplexCRT/security/advisories/new).

## Troubleshooting

- **Missing in Ports:** Run **Update Games Lists** in EmulationStation.
- **Off-center picture across all of Batocera:** Tune **CRT > Grid Tool** and **Geometry** in EmulationStation before calibrating inside BatoplexCRT.
- **System probe for bug reports:** Run `bash /userdata/system/batoplex-1.1.0/probe.sh [plex-server-url]` on Batocera to inspect the Batocera version, Python/`pygame`/`mpv`, active video mode, and server reachability. Scrub private addresses before sharing output.

## Build from source

From a clean checkout with Python 3.9+:

```sh
sh tools/build.sh
```

The archive and `.sha256` checksum are written to `dist/`. For optional projectM/MilkDrop builds, see [native/THIRD-PARTY.md](https://github.com/overscanindustries/BatoplexCRT/blob/main/native/THIRD-PARTY.md).
