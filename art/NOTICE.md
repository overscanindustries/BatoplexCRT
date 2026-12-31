# Batoplex artwork

- `dvd-logo.png`, `dvd-logo-oval.png` and `dvd-logo-mark.png`: made by `tools/make_dvd_logo.py` from Wikimedia Commons
  [File:DVD-Video Logo.svg](https://commons.wikimedia.org/wiki/File:DVD-Video_Logo.svg),
  public domain (simple text and shapes). The DVD Video logo is a trademark of DVD
  Format/Logo Licensing Corporation. Batoplex is not affiliated with that company and uses
  the logo as a tribute to the idle screens of DVD players.
- `saver/*.png` contains the pixel art for Aquarium. Batoplex releases this art
  under the repository's MIT license. The first drafts came from an image model. Each
  sheet was then reduced to a pixel grid and a small palette and checked by hand. No sprite,
  frame or palette is taken from another screen saver.
- Google Nano Banana 3 generated `batoplex-icon.png` and `batoplex-logo.png` through OpenRouter.
- `batoplex-cover.png` combines the original television icon and lettering with printed stripes and a video cassette.
  OpenAI generated the initial design. Codex drew the stripes, shadows, and cassette in Swift.
- The Classic aquarium uses the `saver/classic_*.png` sprites under the project MIT license.
- OpenAI generated `theme-preview.png` for the fictional movie *The Last Orbit*.

## Local Weather

- The offline map in `saver/weather.zip` uses [Natural Earth](https://www.naturalearthdata.com/) public domain data.
- [GeoNames](https://www.geonames.org/export/) supplies the city names and locations under [Creative Commons Attribution 4.0](https://creativecommons.org/licenses/by/4.0/).
  Batoplex selects populated places, rounds the coordinates and groups them by map tile.
- The project owner supplied the Gemini-generated Local Weather logo in `saver/weather-logo.jpeg`.
- Batoplex draws the weather symbols and the original bitmap lettering in pygame.
  For other characters, it uses [Liberation Sans Bold](https://github.com/liberation-fonts/liberation-fonts) under the [SIL Open Font License](../fonts/OFL-Liberation.txt).

To rebuild the atlas, put these archives in one directory.

- [Land](https://naturalearth.s3.amazonaws.com/50m_physical/ne_50m_land.zip) and [lakes](https://naturalearth.s3.amazonaws.com/50m_physical/ne_50m_lakes.zip)
- [Roads](https://naturalearth.s3.amazonaws.com/10m_cultural/ne_10m_roads.zip)
- [Country borders](https://naturalearth.s3.amazonaws.com/50m_cultural/ne_50m_admin_0_boundary_lines_land.zip)
- [State and province borders](https://naturalearth.s3.amazonaws.com/10m_cultural/ne_10m_admin_1_states_provinces_lines.zip)
- [Cities](https://download.geonames.org/export/dump/cities15000.zip)

Run `python3 tools/make_weather_map.py DIRECTORY` from the project root.
