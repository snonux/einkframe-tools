#!/usr/bin/env bash
# Generate original retro-futurist wallpapers for the OpenPaper L with Gemini.
#
# Reads gemini_prompts.tsv (slug<TAB>scene prompt) from this repo, calls ComicForge's
# single-image mode (--prompt) at 4:3, keeps the raw PNG under
# $EINKFRAME_ASSETS/source/landscape/ and writes a display-ready 1600x1200 JPEG under
# $EINKFRAME_ASSETS/openpaper-l/landscape/. The pictures stay outside git because the
# collection mixes our originals with personal-use downloads; see AGENTS.md.
#
# The shared STYLE string is passed via --style so every scene gets the same
# Spectra 6 friendly look (see AGENTS.md): flat black/cream/red/mustard/blue/green
# palette, screen-print texture, no neon magenta/cyan, no text.
#
# Slugs whose display JPEG already exists are skipped, so reruns only fill gaps.
# Delete a JPEG to regenerate it. Pass slugs as arguments to limit the run.
#
# After generating, every gen-* JPEG is checked with check_openpaper.py against
# the OpenPaper L requirements (1600x1200 RGB, little cyan/magenta/purple, few
# murky shadows). Dithered Spectra 6 previews go to $WORK_DIR/spectra6/. A WARN
# line means: look at the preview and consider rewording the prompt.
#
# Needs: GOOGLE_API_KEY, ImageMagick (magick), Python 3 with Pillow and numpy,
# ~/git/comicforge/comicforge. Set EINKFRAME_ASSETS, COMICFORGE or WORK_DIR to
# override paths.
set -euo pipefail

readonly HERE="$(cd "$(dirname "$0")" && pwd)"
readonly COMICFORGE="${COMICFORGE:-$HOME/git/comicforge/comicforge}"
readonly PROMPTS="$HERE/gemini_prompts.tsv"
readonly ASSETS="${EINKFRAME_ASSETS:-$HOME/syncthing/earth/OpenPaperPictures/images}"
readonly RAW_DIR="$ASSETS/source/landscape"
readonly OUT_DIR="$ASSETS/openpaper-l/landscape"
readonly WORK_DIR="${WORK_DIR:-$(mktemp -d)}"

readonly STYLE="vintage 1960s science-fiction paperback cover and travel poster art, \
screen-printed illustration with large areas of flat color, limited palette of black, \
warm cream, brick red, mustard yellow, cobalt blue and muted green only, visible halftone \
dots and paper grain, bold silhouettes, one clear focal subject kept away from the image \
edges, high contrast, no neon magenta, no cyan, no purple, no smooth gradients, \
no glossy highlights, not photorealistic, no text, no lettering, no logos, no border"

# wanted SLUG -> true if no slug filter was given or SLUG is in the filter list.
wanted() {
    local slug="$1"; shift
    [[ $# -eq 0 ]] && return 0
    local s
    for s in "$@"; do [[ "$s" == "$slug" ]] && return 0; done
    return 1
}

# generate_one SLUG PROMPT -> raw PNG + 1600x1200 JPEG for one scene.
generate_one() {
    local slug="$1" prompt="$2"
    local out="$OUT_DIR/$slug-1600x1200.jpg"
    if [[ -f "$out" ]]; then
        echo "skip $slug (exists)"
        return 0
    fi
    echo "generate $slug"
    "$COMICFORGE" --prompt "$prompt" --style "$STYLE" --aspect-ratio 4:3 \
        --no-ultra-realistic --slug "$slug" --output "$WORK_DIR" </dev/null
    local png="$WORK_DIR/comics/assets/$slug/prompt.png"
    cp "$png" "$RAW_DIR/$slug.png"
    # Fill the native 4:3 frame (center crop if Gemini's ratio is slightly off).
    magick "$png" -resize '1600x1200^' -gravity center -extent 1600x1200 \
        -strip -colorspace sRGB -quality 92 "$out"
}

main() {
    mkdir -p "$RAW_DIR" "$OUT_DIR"
    local slug prompt
    while IFS=$'\t' read -r slug prompt; do
        [[ -z "$slug" || "$slug" == \#* ]] && continue
        wanted "$slug" "$@" || continue
        generate_one "$slug" "$prompt" || echo "FAILED $slug" >&2
    done < "$PROMPTS"
    # Report only; a WARN does not fail the run, so one weak image never blocks the rest.
    EINKFRAME_ASSETS="$ASSETS" python3 "$HERE/check_openpaper.py" --preview "$WORK_DIR/spectra6" || true
    echo "Spectra 6 previews: $WORK_DIR/spectra6"
}

main "$@"
