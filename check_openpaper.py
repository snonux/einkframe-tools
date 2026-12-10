#!/usr/bin/env python3
"""Check display JPEGs against the OpenPaper L / Spectra 6 guidance in AGENTS.md.

For every image given on the command line (default: the generated
$EINKFRAME_ASSETS/openpaper-l/landscape/gen-*.jpg, where EINKFRAME_ASSETS defaults to
~/syncthing/earth/OpenPaperPictures/images) it reports:

  * size and mode      - must be exactly 1600x1200 RGB (native 4:3 landscape)
  * neon %             - share of saturated magenta/cyan/purple pixels; Spectra 6
                         has no ink for these, so they dither into noise
  * murky %            - share of dark-but-not-black pixels (brightest channel 40-99);
                         solid black is a native ink and fine, but murky shadows
                         dither into grainy noise, like a dim photo
  * palette error      - mean distance (0-441) to the nearest native Spectra 6 ink;
                         lower means the art already lives in the panel's palette

With --preview DIR it also writes a Floyd-Steinberg dithered simulation of each
image onto the six panel inks, so you can see roughly how it will look on the
display. The ink RGB values are approximations of how the printed inks appear,
not the pure driver values, so the preview is deliberately muted.
"""
import argparse
import glob
import os
import sys

import numpy as np
from PIL import Image

# Pictures live outside this repo; see AGENTS.md.
ASSETS = os.environ.get(
    "EINKFRAME_ASSETS", os.path.expanduser("~/syncthing/earth/OpenPaperPictures/images"))
WIDTH, HEIGHT = 1600, 1200

# Approximate on-panel appearance of the Spectra 6 inks.
INKS = np.array([
    (25, 30, 33),     # black
    (232, 232, 224),  # white / paper
    (239, 222, 68),   # yellow
    (178, 19, 24),    # red
    (33, 87, 186),    # blue
    (18, 95, 32),     # green
], dtype=np.float32)

# Thresholds above which an image is flagged for a closer look.
MAX_NEON_PCT = 5.0
MAX_MURKY_PCT = 30.0


def neon_share(hsv):
    """Percent of saturated, reasonably bright pixels in the cyan..magenta hues.

    Pillow hue is 0-255; cyan ~128, purple ~190, magenta ~213. Blue (~170) is a
    native ink and sky/steel blue sits at ~140-150, so the cyan band stops at 139
    and the magenta band starts at 180 to avoid flagging ordinary blue skies.
    """
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    vivid = (s > 140) & (v > 110)
    cyan = (h >= 115) & (h < 140)
    purple_magenta = (h >= 180) & (h < 240)
    return 100.0 * np.mean(vivid & (cyan | purple_magenta))


def palette_error(rgb):
    """Mean Euclidean distance from each pixel to its nearest ink (sampled)."""
    px = rgb.reshape(-1, 3)[::17].astype(np.float32)
    d = np.linalg.norm(px[:, None, :] - INKS[None, :, :], axis=2)
    return float(d.min(axis=1).mean())


def spectra6_preview(img, out_path):
    """Write a Floyd-Steinberg dithered simulation onto the six inks."""
    pal = Image.new("P", (1, 1))
    flat = [int(c) for ink in INKS for c in ink]
    pal.putpalette(flat + flat[:3] * (256 - len(INKS)))
    img.quantize(palette=pal, dither=Image.Dither.FLOYDSTEINBERG).convert("RGB").save(
        out_path, quality=90)


def check(path, preview_dir):
    """Print one report line; return True if the image passes all checks."""
    img = Image.open(path)
    problems = []
    if img.size != (WIDTH, HEIGHT):
        problems.append(f"size {img.size[0]}x{img.size[1]}")
    if img.mode != "RGB":
        problems.append(f"mode {img.mode}")
    img = img.convert("RGB")
    rgb = np.asarray(img)
    neon = neon_share(np.asarray(img.convert("HSV")))
    bright = rgb.max(axis=2)
    murky = 100.0 * np.mean((bright >= 40) & (bright < 100))
    err = palette_error(rgb)
    if neon > MAX_NEON_PCT:
        problems.append("neon")
    if murky > MAX_MURKY_PCT:
        problems.append("murky")
    status = "OK  " if not problems else "WARN"
    print(f"{status} {os.path.basename(path):48s} neon {neon:5.1f}%  murky {murky:5.1f}%  "
          f"palette-err {err:5.1f}  {' '.join(problems)}")
    if preview_dir:
        name = os.path.splitext(os.path.basename(path))[0] + "-spectra6.jpg"
        spectra6_preview(img, os.path.join(preview_dir, name))
    return not problems


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("images", nargs="*")
    ap.add_argument("--preview", metavar="DIR", help="write dithered Spectra 6 previews here")
    args = ap.parse_args()
    paths = args.images or sorted(glob.glob(os.path.join(ASSETS, "openpaper-l/landscape/gen-*.jpg")))
    if args.preview:
        os.makedirs(args.preview, exist_ok=True)
    ok = [check(p, args.preview) for p in paths]
    print(f"{sum(ok)}/{len(ok)} pass")
    return 0 if all(ok) else 1


if __name__ == "__main__":
    sys.exit(main())
