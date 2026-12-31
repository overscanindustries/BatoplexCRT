# Optional projectM Visualizer

Optional local builds can include `bpx-milkdrop`, which statically links [projectM v4.1.8](https://github.com/projectM-visualizer/projectm/tree/4967dc003e5206d7df3ff447287f7609c47d2343) under the [LGPL-2.1-or-later](projectM-LICENSE.txt).

## Build for local use

1. Install Docker and Python 3.9+.
2. From a clean checkout, run:

   ```sh
   BATOPLEX_WITH_NATIVE=1 sh tools/build.sh
   ```

3. Install the archive from `dist/` and keep the matching `projectm-4.1.8-src.tar.gz` source archive.
4. Press **Y** on **Now Playing** to open the visualizer.

## MilkDrop presets

The projectM build includes [12 MilkDrop presets](presets/). Press **Left / Right** to change presets. Press **X** to stop or resume automatic changes.

To add more presets, copy your `.milk` files and textures to `/userdata/system/batoplex/data/visualizer/`.

Nine presets come from `Milkdrop(phalex).zip`. The archive contains no separate license file. BatoplexCRT increases the brightness of Glowsticks and Digital Smoke. Digital Smoke also has stronger color changes. Staring Into the Sun has an amber outline.

Three presets come from [Cream of the Crop](https://github.com/projectM-visualizer/presets-cream-of-the-crop).

- Flexi — reality tunnel
- LuxXx — Absinthe with MC Escher
- ORB — Waaa

## Rebuild with a modified projectM

1. Check out the matching BatoplexCRT release in a fresh directory and extract the source archive:

   ```sh
   mkdir -p native/.cache
   tar xzf /path/to/projectm-4.1.8-src.tar.gz -C native/.cache
   ```

2. Edit the source under `native/.cache/projectm` and rebuild with Docker:

   ```sh
   LOCAL_PROJECTM=1 sh native/build.sh
   ```

3. Replace the installed `native/bpx-milkdrop` with `native/bpx-milkdrop-local`, keeping the filename and execute permissions.
