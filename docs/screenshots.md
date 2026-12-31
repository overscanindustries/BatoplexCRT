# Reproduce the browsing screenshots

[The screenshot tool](../tools/screenshots.py) runs the BatoplexCRT screens with a fixed animation clock.
It captures 640×480 pixels before the Flicker Filter. It uses the Stock theme and the default safe area.

The public examples use a selection of films and shows from Plex.
The Home rows and the small video library use that selection. They do not show a user's activity.

| File | Selection |
|---|---|
| `home.png` | Jurassic Park |
| `detail.png` | Akira |
| `library.png` | Eight films in title order |
| `episodes.png` | Cowboy Bebop, season 1, episode 1 |
| `hackers.png`, `liquid-sky.png`, `rollerboys.png` | Other selections on Home |

## Record the selection once

Use a source checkout with Python 3.9 or later and pygame 2.
The installer does not include the tool. On Batocera, you can copy the script to the box and use the installed app.

1. Sign in to Plex in BatoplexCRT.
2. Check `MOVIES` and `SHOWS` in the script. The tool uses the first match for each type, title and year on the home server.
3. Run these commands from the source directory on the box.

```sh
export PYTHONPATH=.
work=/userdata/system/batoplex-screenshots
mkdir -p "$work"
cp tools/screenshots.py "$work/"
python3 "$work/screenshots.py" record "$work/selection" "$work/images"
```

For an installed app, copy the script to `$work/screenshots.py` first.
Run the Python command from `/userdata/system/batoplex` with `PYTHONPATH=.`.

Keep `selection` private and outside the repository. It contains the selected metadata and original artwork at the sizes the app requested.
The tool omits credentials, server identifiers, file paths and playback progress. It refuses to replace an existing selection.

## Render the same screens offline

Run these commands on the box. The tool reads the saved files without contacting Plex.
Use the same app version and pygame build to reproduce the same pixels.

```sh
cd /userdata/system/batoplex
export PYTHONPATH=.
work=/userdata/system/batoplex-screenshots
python3 "$work/screenshots.py" render "$work/selection" "$work/check"
(cd "$work/images" && sha256sum *.png) | (cd "$work/check" && sha256sum -c -)
```

A layout change can require new artwork sizes. If the tool reports missing artwork, record a new selection in a separate folder.
Review each image before publication. Copy only the four public images to `docs/images/`.

## Photograph the TV

The [Trinitron photograph](images/trinitron.jpg) shows the Home capture on a Sony monitor at 480i.
Run this command from the same shell. The tool centers the image without scaling or changing the video mode.

```sh
DISPLAY=:0 python3 "$work/screenshots.py" show "$work/images/home.png"
```

Press a key or click the mouse to close the image. The window closes automatically after 10 minutes.
