# Install BatoplexCRT 1.0 beta

The installer targets **Batocera 43 on x86_64**. BatoplexCRT appears as **Batoplex** in **Ports**.
It keeps its files under `/userdata`. It leaves the system overlay and video modes unchanged.

You need a Plex Media Server and Secure Shell (SSH) access to Batocera as `root`.
Check the password under **Main Menu > System Settings > Security** in Batocera.
Restrict the `system` network share to trusted devices before you sign in.

## Get the installer

Open [Releases](https://github.com/overscanindustries/BatoplexCRT/releases).
Under **Assets** for **v1.0.0**, download both files.

- `batoplex-1.0.0.tar.gz` contains the installer.
- `batoplex-1.0.0.tar.gz.sha256` contains its checksum.

GitHub also lists source archives. These require a build step.
If the installer is unavailable, [build it from source](#build-from-source).

## Verify the archive

Open a terminal in the directory that contains both files.
For a local build, use `dist/`.
Run the command for your computer.

**macOS**

```sh
shasum -a 256 -c batoplex-1.0.0.tar.gz.sha256
```

**Linux**

```sh
sha256sum -c batoplex-1.0.0.tar.gz.sha256
```

Continue only if the result is `batoplex-1.0.0.tar.gz: OK`.
If the check fails, download both files again from the same release.

## Install

1. Exit Batoplex if it is open.
2. On your computer, replace `batocera.local` with the address of your Batocera system if necessary.
3. Copy the verified archive to Batocera.

   ```sh
   scp batoplex-1.0.0.tar.gz root@batocera.local:/userdata/system/
   ```

4. Connect to Batocera.

   ```sh
   ssh root@batocera.local
   ```

5. Extract the archive on Batocera.

   ```sh
   cd /userdata/system && tar xzf batoplex-1.0.0.tar.gz
   ```

6. If necessary, [check the system](#check-the-system) before installation.
7. Run the installer on Batocera.

   ```sh
   bash /userdata/system/batoplex-1.0.0/install.sh
   ```

   The installer requires Python 3.9 or later and `pygame`.
   Without `mpv`, you can browse your libraries, but you cannot play media.
   The audio spectrum requires `parec`.

8. Open **Ports > Batoplex** in EmulationStation.
9. If Batoplex shows a code, enter it at [plex.tv/link](https://plex.tv/link) on another device.
10. If the television cuts off the picture, open **Settings > TV Setup > Screen Calibration**.
    Follow the [calibration steps](https://github.com/overscanindustries/BatoplexCRT/blob/main/docs/configuration.md#screen-calibration).
    If all Batocera screens are off center, check **CRT > Grid Tool** and **Geometry** in EmulationStation first.

After a successful installation, you can remove the extracted `batoplex-1.0.0/` directory and the archive from `/userdata/system/`.
Keep `/userdata/system/batoplex/`. It contains the installed application and your data.

## Check the system

The optional probe reads the Batocera version, Python, `pygame`, `mpv`, and the active video output and mode.
Run it on Batocera after extraction.

```sh
bash /userdata/system/batoplex-1.0.0/probe.sh
```

To check connectivity, add the address of your Plex server after `probe.sh`.
Omit tokens and passwords. Remove private details from any output that you share.

## Update

Exit Batoplex. Keep a private backup of `/userdata/system/batoplex/data/`.
[Verify the new archive](#verify-the-archive). Then follow the [installation steps](#install).
The installer keeps your sign-in, preferences, channels, and radio stations.

- Version 1.0.0 uses the mpv spectrum. The update removes previously packaged projectM files and presets from installations with a file list.
  It keeps your files in `data/visualizer/`. See the [optional projectM build](https://github.com/overscanindustries/BatoplexCRT/blob/main/native/THIRD-PARTY.md).
- If your previous screen saver is unavailable, Batoplex selects **Aquarium**.
  **Shuffle** keeps your remaining choices. The visualizer starts automatically during music playback when the idle timer expires.

### Interrupted updates

Run the verified installer again. It restores the previous files before it retries the update.
Keep the hidden `.batoplex-update` record and `.batoplex-*` directories until recovery finishes.

If you see `File changed during recovery`, the installer stopped to protect a changed file.
Back up the file at the reported path. Move it outside the installation directories before you retry.

If you see `Unrecognized Batoplex directory`, check the `INSTALLED` record.
Back up the existing directory before you move it out of the installation path.

## Start on Boot

Enable **Settings > Account & System > Start on Boot** to start Batoplex with Batocera.
Batoplex asks before it replaces another startup game. Disabling this setting does not restore that game.
You can also select **Launch this game at startup** in the EmulationStation game menu for **Ports > Batoplex**.

## Ports artwork

Look for the cream television with a turquoise play symbol.
The installer puts the cover, thumbnail, and logo in `/userdata/roms/ports/images/` and updates `gamelist.xml`.
If the entry or artwork is missing, run **Update Games Lists** in EmulationStation.
Removal restores previous artwork references unless you changed them after installation.

## Remove

Exit Batoplex. Run **one** of these commands on Batocera.

**Keep your data**, including sign-in and settings.

```sh
bash /userdata/system/batoplex/uninstall.sh --keep-data
```

**Delete the application and all its data**, including custom presets, saved stations, and sign-in details.

```sh
bash /userdata/system/batoplex/uninstall.sh
```

After full removal, remove **Batoplex** from [Plex devices](https://plex.tv/devices).

## Files and security

| Path | Contents |
|---|---|
| `/userdata/system/batoplex/VERSION` | Installed version |
| `/userdata/system/batoplex/batoplex/` | Application files |
| `/userdata/system/batoplex/data/auth.json` | Plex sign-in tokens (mode `0600`) |
| `/userdata/system/batoplex/data/settings.json` | [Configuration](https://github.com/overscanindustries/BatoplexCRT/blob/main/docs/configuration.md) and calibration |
| `/userdata/system/batoplex/data/*.log` | Application and launcher logs |
| `/userdata/roms/ports/Batoplex.sh` | Ports launcher |
| `/userdata/roms/ports/Batoplex.sh.keys` | **Hotkey + Start** mapping |

Keep your data directory and backups private. [Report security issues privately](https://github.com/overscanindustries/BatoplexCRT/security/advisories/new).

## Build from source

Use Python 3.9 or later. Open a terminal in a clean checkout of the release source.
Run the standard build.

```sh
sh tools/build.sh
```

The build writes the installer archive and checksum to `dist/`.
[Verify the archive](#verify-the-archive) before installation.
