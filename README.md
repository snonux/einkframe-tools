# einkframe-tools

Tools, prompts and style guidance for the pictures on my e-ink picture frames. The only frame so far is the **OpenPaper L**, a 13.3" E Ink Spectra 6 panel at 1600 × 1200 that has six native inks: black, white, red, yellow, blue and green.

Spectra 6 renders everything else by dithering, so the best pictures look like an old printed sci-fi paperback or travel poster: flat colors, bold shapes and halftone texture, not neon gradients. The tools here generate such pictures and check whether a picture suits the panel.

## Examples

All generated with [`generate_gemini.sh`](generate_gemini.sh) from [`gemini_prompts.tsv`](gemini_prompts.tsv). Like the rest of the repo, they are MIT licensed.

| | |
|---|---|
| ![Lunar lander under a red planet](examples/gen-red-planet-lander.jpg) | ![Family breakfast in a moon home](examples/gen-family-breakfast-moon-window.jpg) |
| ![Fishing at a glowing alien lake](examples/gen-lake-glowing-water.jpg) | ![Jetpack flyer above a future city](examples/gen-woman-jetpack-city.jpg) |
| ![Cosmonaut and rocket, constructivist poster](examples/gen-soviet-cosmonaut.jpg) | ![Floating market in an ocean city](examples/gen-floating-market-sea-city.jpg) |
| ![Skaters under an aurora on an icy moon](examples/gen-glacier-aurora-skaters.jpg) | ![Domed city with monorail and rocket](examples/gen-monorail-city.jpg) |

## What is in here

| File | Purpose |
|---|---|
| [`generate_gemini.sh`](generate_gemini.sh) | Generates original pictures with Google Gemini through [ComicForge](https://github.com/snonux/comicforge)'s single-image mode at 4:3. It applies a shared Spectra 6 style and writes display-ready 1600 × 1200 JPEGs. |
| [`gemini_prompts.tsv`](gemini_prompts.tsv) | One `slug<TAB>scene` line per generated picture. |
| [`check_openpaper.py`](check_openpaper.py) | Checks pictures against the panel: exact size, neon cyan/magenta/purple share, murky shadows. It can write dithered Spectra 6 previews. |
| [`fetch_more.py`](fetch_more.py) | Downloader and converter used to build the original collection from NASA, Wikimedia Commons and wallpaper sites. |
| [`AGENTS.md`](AGENTS.md) | Display specs, the style guide and the full generation workflow. Written for people and coding agents. |
| [`docs/IMAGE_SOURCES.md`](docs/IMAGE_SOURCES.md) | Where every picture in the collection came from, with its rights note. |
| [`data/`](data/) | Download manifest and log from `fetch_more.py`. |

## Where the pictures are

The picture collection is **not** in this repository. Most of it is licensed for personal use only, so it stays in a local, Syncthing-synced folder. The scripts find it through `EINKFRAME_ASSETS`, which defaults to `~/syncthing/earth/OpenPaperPictures/images`:

```
$EINKFRAME_ASSETS/
  openpaper-l/landscape/   display-ready 1600 × 1200 JPEGs (preferred)
  openpaper-l/portrait/    portrait art on a 4:3 paper canvas
  source/                  untouched originals
```

## Quick start

Requirements:
- `GOOGLE_API_KEY`;
- a built [ComicForge](https://github.com/snonux/comicforge) at `~/git/comicforge/comicforge`, or set `COMICFORGE`;
- ImageMagick;
- Python 3 with Pillow and numpy.

```bash
# add a scene (scene only; the script adds the style)
printf 'gen-my-scene\tA lighthouse keeper on a moon of Saturn\n' >> gemini_prompts.tsv

# generate the missing pictures, then check all generated ones
./generate_gemini.sh

# check any picture and write dithered Spectra 6 previews
./check_openpaper.py --preview /tmp/spectra6 path/to/picture.jpg
```

## License

[MIT](LICENSE) for everything in this repository: code, prompts, docs and the example pictures in `examples/`.

The picture collection described in `docs/IMAGE_SOURCES.md` is not part of this repository. Each picture in it keeps its own license.
