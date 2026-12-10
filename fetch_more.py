#!/usr/bin/env python3
"""Download free/personal-use retro-futurist wallpapers and convert for OpenPaper L.

The pictures are not part of this repository (many are personal-use only), so the
script writes into a separate assets directory, EINKFRAME_ASSETS (default
~/syncthing/earth/OpenPaperPictures/images), which holds source/ and openpaper-l/.
The download manifest is tooling metadata and lives in this repo under data/; its
"file" and "display" entries stay relative to the assets directory.
"""

from __future__ import annotations

import json
import os
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parent
ROOT = Path(os.environ.get(
    "EINKFRAME_ASSETS", Path.home() / "syncthing/earth/OpenPaperPictures/images"))
SOURCE_L = ROOT / "source" / "landscape"
SOURCE_P = ROOT / "source" / "portrait"
OUT_L = ROOT / "openpaper-l" / "landscape"
OUT_P = ROOT / "openpaper-l" / "portrait"
MANIFEST = REPO / "data" / "new_downloads_manifest.json"
UA = "OpenPaperPictures/1.0 (personal home wallpaper collection)"
PAPER = "#f3e6c8"
TARGET = (1600, 1200)

def http_get(url: str, dest: Path | None = None, retries: int = 3) -> bytes | None:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=90) as resp:
                data = resp.read()
            if dest is not None:
                dest.write_bytes(data)
            return data
        except Exception as exc:  # noqa: BLE001
            wait = 2 ** attempt
            print(f"  retry {attempt+1}/{retries} for {url}: {exc}; sleep {wait}s")
            time.sleep(wait)
    return None


def save_download(url: str, dest: Path) -> bool:
    if dest.exists() and dest.stat().st_size > 10_000:
        print(f"  skip existing {dest.name}")
        return True
    print(f"  GET {url}")
    data = http_get(url, dest)
    if not data or len(data) < 5000:
        if dest.exists():
            dest.unlink(missing_ok=True)
        print(f"  FAIL {dest.name}")
        return False
    # reject HTML error pages
    head = data[:200].lstrip().lower()
    if head.startswith(b"<!doctype") or head.startswith(b"<html"):
        dest.unlink(missing_ok=True)
        print(f"  FAIL html {dest.name}")
        return False
    print(f"  ok {dest.name} ({len(data)} bytes)")
    return True


def nasa_orig(nasa_id: str) -> str:
    return f"https://images-assets.nasa.gov/image/{nasa_id}/{nasa_id}~orig.jpg"


def commons_special(filename: str) -> str:
    # Follow redirects via Special:FilePath
    enc = urllib.parse.quote(filename)
    return f"https://commons.wikimedia.org/wiki/Special:FilePath/{enc}"


def download_via_redirect(url: str, dest: Path) -> bool:
    if dest.exists() and dest.stat().st_size > 10_000:
        print(f"  skip existing {dest.name}")
        return True
    print(f"  GET(redir) {url}")
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=90) as resp:
            data = resp.read()
    except Exception as exc:  # noqa: BLE001
        print(f"  FAIL {dest.name}: {exc}")
        return False
    if not data or len(data) < 5000:
        print(f"  FAIL small {dest.name}")
        return False
    head = data[:200].lstrip().lower()
    if head.startswith(b"<!doctype") or head.startswith(b"<html"):
        print(f"  FAIL html {dest.name}")
        return False
    dest.write_bytes(data)
    print(f"  ok {dest.name} ({len(data)} bytes)")
    return True


def alphacoders_image_url(image_id: str) -> str | None:
    page = f"https://wall.alphacoders.com/big.php?i={image_id}"
    html = http_get(page)
    if not html:
        return None
    text = html.decode("utf-8", errors="ignore")
    # Prefer the big download link patterns used by Alpha Coders
    patterns = [
        rf'https://images\d*\.alphacoders\.com/\d+/{image_id}\.[a-zA-Z0-9]+',
        rf'https://pic\d*\.alphacoders\.com/\d+/{image_id}\.[a-zA-Z0-9]+',
        rf'src="(https://[^"]+/{image_id}\.(?:jpg|jpeg|png|webp))"',
    ]
    for pat in patterns:
        m = re.search(pat, text, re.I)
        if m:
            return m.group(1) if m.lastindex else m.group(0)
    # fallback: any imagesN CDN with this id
    m = re.search(rf'(https://images\d*\.alphacoders\.com/\d+/{image_id}\.[a-zA-Z0-9]+)', text, re.I)
    return m.group(1) if m else None


def convert_one(src: Path, out_dir: Path, orientation_hint: str) -> Path | None:
    from PIL import Image, ImageOps

    try:
        im = Image.open(src)
        im = ImageOps.exif_transpose(im)
        im = im.convert("RGB")
    except Exception as exc:  # noqa: BLE001
        print(f"  convert open fail {src.name}: {exc}")
        return None

    w, h = im.size
    is_portrait = h > w if orientation_hint == "auto" else orientation_hint == "portrait"
    out = out_dir / f"{src.stem}-1600x1200.jpg"
    tw, th = TARGET

    if is_portrait:
        # Fit onto warm paper canvas, preserving full artwork
        scale = min(tw / w, th / h)
        nw, nh = max(1, int(w * scale)), max(1, int(h * scale))
        resized = im.resize((nw, nh), Image.Resampling.LANCZOS)
        canvas = Image.new("RGB", (tw, th), PAPER)
        canvas.paste(resized, ((tw - nw) // 2, (th - nh) // 2))
        result = canvas
    else:
        # Center-crop to 4:3 then scale
        target_ratio = tw / th
        ratio = w / h
        if ratio > target_ratio:
            new_w = int(h * target_ratio)
            left = (w - new_w) // 2
            im = im.crop((left, 0, left + new_w, h))
        else:
            new_h = int(w / target_ratio)
            top = (h - new_h) // 2
            im = im.crop((0, top, w, top + new_h))
        result = im.resize((tw, th), Image.Resampling.LANCZOS)

    result.save(out, "JPEG", quality=90, optimize=True)
    # strip metadata by re-saving without exif (already done)
    print(f"  converted {out.name}")
    return out


def main() -> None:
    # Create the output folders here, not at import time, so importing is side-effect free.
    for d in (SOURCE_L, SOURCE_P, OUT_L, OUT_P):
        d.mkdir(parents=True, exist_ok=True)
    records: list[dict] = []

    # --- 1) NASA JPL Visions of the Future (free to download/print) ---
    jpl_base = (
        "https://web.archive.org/web/20201231212615im_/"
        "http://www.jpl.nasa.gov/visions-of-the-future/images"
    )
    jpl = [
        ("grand_tour", "portrait"),
        ("mars", "portrait"),
        ("venus", "portrait"),
        ("earth", "portrait"),
        ("ceres", "portrait"),
        ("enceladus", "portrait"),
        ("europa", "portrait"),
        ("jupiter", "portrait"),
        ("titan", "portrait"),
        ("kepler16b", "portrait"),
        ("kepler186f", "portrait"),
        ("nightlife", "portrait"),  # PSO J318.5-22
        ("trappist", "portrait"),
        ("51pegasib", "portrait"),
        ("55-cancri-e", "portrait"),
        ("atomic-clock-blue", "portrait"),
        ("atomic-clock-orange", "portrait"),
        ("atomic-clock-red", "portrait"),
        ("superearth", "portrait"),
    ]
    print("=== NASA JPL Visions of the Future ===")
    for name, orient in jpl:
        dest_dir = SOURCE_P if orient == "portrait" else SOURCE_L
        dest = dest_dir / f"nasa-jpl-{name}.jpg"
        url = f"{jpl_base}/{name}.jpg"
        ok = save_download(url, dest)
        records.append(
            {
                "file": str(dest.relative_to(ROOT)),
                "source": "https://www.jpl.nasa.gov/galleries/visions-of-the-future/",
                "rights": "NASA/JPL free download for personal print/display",
                "ok": ok,
                "orient": orient,
            }
        )
        time.sleep(0.4)

    # --- 2) NASA Ames space-colony artist concepts ---
    print("=== NASA space colony / Guidice / Davis ===")
    nasa_ids = [
        ("ARC-1976-AC76-0525", "landscape"),
        ("ARC-1976-AC76-0297", "landscape"),
        ("ARC-1976-AC76-0296", "landscape"),
        ("ARC-1975-AC75-1086-1", "landscape"),
        ("ARC-1975-AC75-1086", "landscape"),
        ("AC76-0628", "landscape"),
        ("ARC-1976-AC76-0965", "landscape"),
        ("ARC-1975-AC75-1924", "landscape"),
        ("ARC-1976-AC76-1089", "landscape"),
        ("ARC-1975-AC75-2621", "landscape"),
        ("ARC-1978-AC78-0330-4", "landscape"),
        ("ARC-1975-AC75-1920", "landscape"),
        ("ARC-1975-AC75-1886", "landscape"),
        ("ARC-1973-AC73-4247-2", "landscape"),
        ("ARC-1973-AC73-4247", "landscape"),
        ("ARC-1977-AC77-0475-7", "landscape"),
        ("ARC-1977-AC77-0475-2", "landscape"),
        ("ARC-1977-AC77-0475-3", "landscape"),
        ("ARC-1975-AC75-1887", "landscape"),
        ("ARC-1975-AC75-1888", "landscape"),
        ("ARC-1975-AC75-1889", "landscape"),
        ("ARC-1975-AC75-1890", "landscape"),
        ("ARC-1976-AC76-0510", "landscape"),
        ("ARC-1976-AC76-0511", "landscape"),
        ("ARC-1976-AC76-0512", "landscape"),
    ]
    for nasa_id, orient in nasa_ids:
        dest_dir = SOURCE_L if orient == "landscape" else SOURCE_P
        dest = dest_dir / f"nasa-{nasa_id.lower()}.jpg"
        ok = save_download(nasa_orig(nasa_id), dest)
        records.append(
            {
                "file": str(dest.relative_to(ROOT)),
                "source": f"https://images.nasa.gov/details-{nasa_id}",
                "rights": "NASA public imagery; see NASA image use policy",
                "ok": ok,
                "orient": orient,
            }
        )
        time.sleep(0.3)

    # --- 3) Wikimedia Commons: France in XXI Century (Villemard / Jean-Marc Côté, PD) ---
    print("=== Commons France in XXI Century ===")
    france = [
        "France in XXI Century. Helicopter.jpg",
        "France in XXI Century. Opera avenue.jpg",
        "France in XXI Century. War cars.jpg",
        "France in XXI Century. School.jpg",
        "France in XXI Century. Correspondance cinema.jpg",
        "France in XXI Century. Electric train.jpg",
        "France in XXI Century. Air firefighters.jpg",
        "France in XXI Century. Electrical construction.jpg",
        "France in XXI Century. Barber.jpg",
        "France in XXI Century. Audio journal.jpg",
        "France in XXI Century. Air ship.jpg",
        "France in XXI Century. Latest fashion.jpg",
        "France in XXI Century. Air rescue.jpg",
        "France in XXI Century. Auto rollers.jpg",
        "France in XXI Century. Dictant courrier.jpg",
        "France in XXI Century. Military cyclists.jpg",
        "France in XXI Century. Une curiosite.jpg",
        "France in XXI Century. Chemical food.jpg",
        "France in XXI Century. Air flowers.jpg",
        "France in XXI Century. Concierge.jpg",
        "France in XXI Century. Chauffage au Radium.jpg",
        "France in XXI Century. Air cup.jpg",
        "France in XXI Century. Phonograph.jpg",
        "France in XXI Century. Toilette madame.jpg",
    ]
    for fname in france:
        slug = re.sub(r"[^a-z0-9]+", "-", Path(fname).stem.lower()).strip("-")
        dest = SOURCE_L / f"commons-{slug}.jpg"
        ok = download_via_redirect(commons_special(fname), dest)
        records.append(
            {
                "file": str(dest.relative_to(ROOT)),
                "source": f"https://commons.wikimedia.org/wiki/File:{urllib.parse.quote(fname)}",
                "rights": "Public domain (En l'an 2000 / Villemard series)",
                "ok": ok,
                "orient": "landscape",
            }
        )
        time.sleep(1.5)  # be gentle with Commons

    # --- 4) More Commons PD / free retrofuturist art ---
    print("=== Commons extra PD / free ===")
    extras = [
        ("Aerial house3.jpg", "landscape"),
        ("Sortie de l'opéra en l'an 2000 by Albert Robida.jpg", "landscape"),
        ("Albert Robida - Cures d'air dans la montagne.jpg", "landscape"),
        ("Popular Mechanics - 1928 04 - Cover.png", "portrait"),
        ("Popular Mechanics - 1928 07 - Cover.png", "portrait"),
        ("Amazing Stories April 1926.jpg", "portrait"),
        ("Amazing Stories August 1926.jpg", "portrait"),
        ("Amazing Stories, April 1926.jpg", "portrait"),
        ("2605 Amazing Stories May 1926.jpg", "portrait"),
        ("2612 Amazing Stories December 1926.jpg", "portrait"),
        ("Amazing Stories 1927 08.jpg", "portrait"),
        ("Spacecolony2.jpeg", "landscape"),
        ("Spacecolony3.jpeg", "landscape"),
        ("Spacecolony4.jpeg", "landscape"),
        ("Island three view from endcap.jpg", "landscape"),
        ("External view of a Bernal sphere 2.jpg", "landscape"),
        ("A bedroom in an off-world colony.jpg", "landscape"),
        ("JPL Visions of the Future, Mars.jpg", "portrait"),
        ("JPL Visions of the Future, Europa.jpg", "portrait"),
        ("JPL Visions of the Future, Grand Tour.jpg", "portrait"),
        ("Cat-Women of the Moon (1953) poster 1.jpg", "landscape"),
        ("Forbiddenplanetposter.jpg", "portrait"),
        ("Marooned_1969_poster.jpg", "portrait"),
        ("Plan 9 from Outer Space, poster, gtfy.07034.jpg", "portrait"),
        ("Attackofthe50ftwoman.jpg", "portrait"),
        ("Invasion of the Body Snatchers (1956 poster).jpg", "portrait"),
        ("The Invisible Ray (1936 poster).jpg", "portrait"),
        ("Day of the triffids poster.jpg", "portrait"),
        ("Fabworldofjulesverne.jpg", "portrait"),
        ("Flashgordontriptomars.jpg", "portrait"),
        ("Rudolf Heinisch, Zukunftsvision Frankfurt am Main, 1925.jpg", "landscape"),
        ("March of Intellect n°2.jpg", "landscape"),
        ("Caricature 1828.jpg", "landscape"),
        ("Diagnosis By Radio, 1925 (telemedicine).webp", "portrait"),
        ("A doctor on the telephone (which is linked up to a televisio Wellcome V0011546.jpg", "landscape"),
    ]
    for fname, orient in extras:
        slug = re.sub(r"[^a-z0-9]+", "-", Path(fname).stem.lower()).strip("-")[:80]
        dest_dir = SOURCE_P if orient == "portrait" else SOURCE_L
        ext = Path(fname).suffix.lower() or ".jpg"
        if ext not in {".jpg", ".jpeg", ".png", ".webp"}:
            ext = ".jpg"
        dest = dest_dir / f"commons-{slug}{ext}"
        ok = download_via_redirect(commons_special(fname), dest)
        records.append(
            {
                "file": str(dest.relative_to(ROOT)),
                "source": f"https://commons.wikimedia.org/wiki/File:{urllib.parse.quote(fname)}",
                "rights": "Wikimedia Commons (public domain or free license; check file page)",
                "ok": ok,
                "orient": orient,
            }
        )
        time.sleep(1.5)

    # --- 5) Alpha Coders personal-use wallpapers (matching existing collection practice) ---
    print("=== Alpha Coders personal-use ===")
    search_terms = [
        "retrofuturism",
        "retro futuristic",
        "synthwave landscape",
        "vaporwave city",
        "outrun",
        "retrowave",
        "sci fi city art",
        "astronaut alien planet",
        "space colony art",
        "flying car future",
        "dieselpunk city",
        "atompunk",
        "raygun gothic",
        "vintage astronaut",
        "retro spaceship",
        "alien planet landscape",
        "futuristic city sunset",
        "neon grid mountains",
        "wireframe landscape",
        "cassette futurism",
        "soviet space art",
        "pulp sci fi",
        "art deco spaceship",
        "orbital habitat",
        "mars colony art",
        "lunar base art",
        "spaceship landing",
        "control room scifi",
        "spaceport art",
        "sky city floating",
    ]
    found_ids: list[str] = []
    for term in search_terms:
        q = urllib.parse.quote_plus(term)
        url = f"https://wall.alphacoders.com/search.php?search={q}"
        print(f"  search {term}")
        html = http_get(url)
        if not html:
            continue
        ids = re.findall(r"big\.php\?i=(\d+)", html.decode("utf-8", errors="ignore"))
        for i in ids:
            if i not in found_ids:
                found_ids.append(i)
        time.sleep(0.8)
        if len(found_ids) >= 120:
            break

    # skip ones already in collection
    existing = {p.name for p in SOURCE_L.iterdir()} | {p.name for p in SOURCE_P.iterdir()}
    already = {"1342791", "1353655", "436526"}
    downloaded = 0
    for image_id in found_ids:
        if image_id in already:
            continue
        if downloaded >= 70:
            break
        img_url = alphacoders_image_url(image_id)
        time.sleep(0.6)
        if not img_url:
            print(f"  no url for {image_id}")
            continue
        ext = Path(urllib.parse.urlparse(img_url).path).suffix.lower() or ".jpg"
        dest = SOURCE_L / f"alphacoders-{image_id}{ext}"
        if dest.name in existing:
            continue
        ok = save_download(img_url, dest)
        if ok:
            downloaded += 1
            records.append(
                {
                    "file": str(dest.relative_to(ROOT)),
                    "source": f"https://wall.alphacoders.com/big.php?i={image_id}",
                    "rights": "Wallpaper Abyss / Alpha Coders — private personal use",
                    "ok": True,
                    "orient": "auto",
                }
            )
        time.sleep(0.4)

    # --- Convert successful new downloads ---
    print("=== Converting to 1600x1200 ===")
    converted = 0
    for rec in records:
        if not rec.get("ok"):
            continue
        src = ROOT / rec["file"]
        if not src.exists():
            continue
        orient = rec.get("orient", "auto")
        # decide out dir from source path or auto
        if "portrait" in str(src.parent) or orient == "portrait":
            out_dir = OUT_P
            hint = "portrait"
        elif orient == "landscape":
            out_dir = OUT_L
            hint = "landscape"
        else:
            # auto based on image
            from PIL import Image

            with Image.open(src) as im:
                w, h = im.size
            if h > w:
                out_dir = OUT_P
                hint = "portrait"
            else:
                out_dir = OUT_L
                hint = "landscape"
        out = convert_one(src, out_dir, hint)
        if out:
            converted += 1
            rec["display"] = str(out.relative_to(ROOT))

    MANIFEST.write_text(json.dumps(records, indent=2))
    ok_count = sum(1 for r in records if r.get("ok"))
    print(f"\nDone. downloaded_ok={ok_count} converted={converted} manifest={MANIFEST}")


if __name__ == "__main__":
    main()
