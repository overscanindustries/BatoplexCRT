# Optional projectM visualizer

The 0.1.1 beta uses the mpv spectrum. It includes no projectM binary or MilkDrop presets.

The optional player links [projectM v4.1.8](https://github.com/projectM-visualizer/projectm/tree/4967dc003e5206d7df3ff447287f7609c47d2343) statically.
The library uses the [GNU Lesser General Public License, version 2.1 or later](projectM-LICENSE.txt).

## Build for local use

1. Install Docker and Python 3.9 or later.
2. Run `BATOPLEX_WITH_NATIVE=1 sh tools/build.sh` in a clean checkout.
3. Install the archive from `dist/`. Keep the matching `projectm-4.1.8-src.tar.gz` source archive.
4. Put your own presets and textures in `/userdata/system/batoplex/data/visualizer/`.

Press **Left** or **Right** to change presets. Press **X** to start or stop automatic changes.

## Rebuild with a modified library

1. Check out the matching Batoplex release in a new directory.
2. Run `mkdir -p native/.cache`.
3. Run `tar xzf /path/to/projectm-4.1.8-src.tar.gz -C native/.cache` with the actual archive path.
4. Change the source in `native/.cache/projectm`.
5. Run `LOCAL_PROJECTM=1 sh native/build.sh` with Docker.
6. Replace the installed `native/bpx-milkdrop` with `native/bpx-milkdrop-local`. Keep the installed filename and execute permissions.

The local rebuild uses the extracted source without Git. The standard projectM build checks the Git commit.
