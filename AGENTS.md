# einkframe-tools

Tools, prompts and guidance for the pictures shown on my e-ink frames. The only frame so far is the OpenPaper L.

## Repository layout

- This repo (`~/git/einkframe-tools`, github.com/snonux/einkframe-tools) holds the code, prompts and docs. Do not commit third-party pictures here: many in the collection are personal-use only, and this repo is public. The only pictures allowed in git are our own Gemini originals in `examples/`. They are MIT licensed like the rest of the repo.
- The pictures live in the local assets folder, `$EINKFRAME_ASSETS`. It defaults to `~/syncthing/earth/OpenPaperPictures/images` and is synced by Syncthing, not git. It has two subfolders:
  - `openpaper-l/{landscape,portrait}/`: display-ready 1600 × 1200 JPEGs;
  - `source/{landscape,portrait}/`: untouched originals.
- `docs/IMAGE_SOURCES.md` lists where every picture came from and its rights note. Add new pictures there.

## OpenPaper L display notes

- Display: 13.3-inch E Ink Spectra 6 color panel.
- Native resolution: 1600 × 1200 pixels, 4:3 landscape aspect ratio.
- Pixel density: 150 ppi.
- Visible image area: approximately 200 × 268 mm.
- Native Spectra 6 base colors: black, white, red, yellow, blue, and green.
- Intermediate shades are rendered through the panel's color processing and dithering; this is not an emissive LCD/OLED display with smooth full-color gradients.
- E Ink describes Spectra 6 as supporting up to 4,096 apparent colors and 16 grayscale levels.
- Prefer native landscape artwork and prepare it at 1600 × 1200 px whenever possible. Keep important text and faces away from the crop edges. Portrait posters can be included as a secondary category, but should not be the default wallpaper format.

## Image style guidance

The display should favor:

- Retro/vintage science-fiction posters and pulp-cover compositions.
- Strong silhouettes, bold geometric forms, and one clear focal subject.
- High contrast and large areas of flat color.
- Palettes based on black, cream/white, red, mustard yellow, blue, and green.
- Screen-print, halftone, paper-grain, and deliberately visible dithering.
- Mid-century travel posters, space-program artwork, Soviet-space aesthetics, and optimistic cassette-futurist graphics.
- Large, bold typography rather than fine print.

Avoid or treat carefully:

- Subtle gradients, low-contrast dark photographs, and glossy highlights.
- Neon magenta, cyan, and purple, which have no direct native ink equivalent.
- Photorealistic skin tones and highly detailed fine linework.
- Designs whose visual appeal depends on smooth shadows or LCD-like saturation.

The intended look is closer to a beautifully printed old science-fiction paperback or travel poster than to a modern backlit wallpaper.

## Additional style reference

The WallpaperAccess “Sci-Fi Retro” gallery is a useful reference for the desired mood: 1980s synthwave landscapes, neon horizons, wireframe mountains, glowing planets, grids, spacecraft, and futuristic city silhouettes. Adapt that mood for Spectra 6 by replacing magenta/cyan/purple-heavy neon gradients with flatter combinations of black, cream, red, yellow, blue, and green, using visible dithering or halftone texture for atmosphere.

Do not download or redistribute images from that gallery unless the individual image has a clear reuse license.

## Generating new images

Claude can't produce raster art itself. New originals are generated with Google Gemini through ComicForge's single-image mode (`~/git/comicforge/comicforge --prompt`, which needs `GOOGLE_API_KEY`). Run everything from this repo:

1. Add one `slug<TAB>scene` line per image to `gemini_prompts.tsv`. Use a `gen-` slug prefix. Describe only the scene: subject, setting and composition. Leave out style words, because the script adds them.
2. Run `./generate_gemini.sh [slug ...]`. It calls Gemini at 4:3 with `--no-ultra-realistic` and the shared `STYLE` text, which carries the palette and texture rules from this file. It saves the raw PNG to `$EINKFRAME_ASSETS/source/landscape/<slug>.png` and writes `$EINKFRAME_ASSETS/openpaper-l/landscape/<slug>-1600x1200.jpg` (center crop, stripped metadata, sRGB, quality 92). Existing JPEGs are skipped; delete one to regenerate it.
3. The script then runs `./check_openpaper.py`. Every image must print `OK`:
   - exactly 1600 × 1200 RGB;
   - at most 5 % vivid cyan/purple/magenta ("neon");
   - at most 30 % murky dark-but-not-black pixels. Solid black is fine because it is a native ink.
   It also writes dithered 6-ink Spectra 6 previews. Look at the preview of any `WARN` image, then reword the scene or regenerate.
4. Look at a contact sheet (`magick montage ... -tile 4x3 -geometry 480x360+4+4`) before keeping a batch. Check for stray text or logos, broken anatomy, and subjects cropped at the edges.
5. List new sets in `docs/IMAGE_SOURCES.md`. Commit and push the prompt and doc changes, but never the generated pictures. The only exception is a downscaled 800 × 600 copy you add to `examples/` for the README gallery.

To check any image, including downloaded ones, run `./check_openpaper.py --preview DIR FILE...`.

`fetch_more.py` is the downloader used for the 2026-11-15 batch. It writes into `$EINKFRAME_ASSETS` and records what it fetched in `data/new_downloads_manifest.json`.

## Sources

- OpenPaper L product specifications: https://paperlesspaper.de/en/openpaper-l
- E Ink Spectra 6 color information: https://shopkits.eink.com/en/product/detail/7.3%27%27Spectra6ePaperDisplay

