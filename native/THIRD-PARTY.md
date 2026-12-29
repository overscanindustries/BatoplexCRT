# Visualizer

The projectM library uses the [GNU Lesser General Public License, version 2.1 or later](projectM-LICENSE.txt).
The player links the library statically. Each native release includes a separate source archive.

- [projectM v4.1.8](https://github.com/projectM-visualizer/projectm/tree/4967dc003e5206d7df3ff447287f7609c47d2343)
- Commit `4967dc003e5206d7df3ff447287f7609c47d2343`

## Rebuild with a modified library

1. Check out the matching Batoplex release in a new directory.
2. Create `native/.cache`.
3. Extract `projectm-4.1.8-src.tar.gz` into that directory.
4. Make your changes in `native/.cache/projectm`.
5. Run `sh native/build.sh` with Docker.
6. Replace the installed `native/bpx-milkdrop` with the new executable.

## MilkDrop presets

Nine presets come from `Milkdrop(phalex).zip`. The archive contains no separate license file.
Batoplex increases brightness in Glowsticks and Digital Smoke.
Digital Smoke also uses stronger color variations.
Staring Into the Sun has a visible amber outline.

Three presets come from [Cream of the Crop](https://github.com/projectM-visualizer/presets-cream-of-the-crop).

- ORB — Waaa
- LuxXx — Absinthe with MC Escher
- Flexi — reality tunnel
