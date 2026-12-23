# AGENTS.md

Repo guide for AI coding agents editing `ur-sriram/ur-sriram`.

## Source of Truth & Build Flow

- **`profile.json`** holds all editable profile copy (`_edit_me`), tech stack, project cards, social links, palette, and Web OS URL. Keep real GitHub metrics accurate (`17` public repos including 2 forks, stars, languages); keep placeholder bio/tagline copy isolated inside `profile.json`.
- **`assets/contributions.json`** holds the live `53×7` GitHub contribution calendar. `.github/workflows/snake.yml` refreshes it nightly (`02:17 UTC`) and commits `assets/contributions.json`, `docs/data/contributions.json`, `assets/snake.svg`, and updated contrib counts in `assets/footer-stamp.svg` with `[skip ci]`. Leave `profile.json` untouched from CI.
- **`scripts/build_snake.py`** uses **Python stdlib only** so CI runs without `pip install`.
  - Offline rebuild: `python scripts/build_snake.py`
  - Live fetch + footer sync: `python scripts/build_snake.py --fetch --update-footer` (reads `GITHUB_TOKEN` or `gh auth token`).
- **`scripts/build_readme.py`** (requires Pillow + NumPy, Windows fonts in `C:\Windows\Fonts`) generates `header.gif`, `about.gif`, `tools.gif`, `upto.gif`, all SMIL SVGs, `README.md`, and syncs `docs/media/` + `docs/data/`. Run it after editing `profile.json` or any generator code.

## Locked Visual Contract

- Palette: `#141414` charcoal photocopy, `#EFE9DC` / `#F4EFE4` aged cream, `#D7CCB4` masking tape, `#E5F344` acid lime, `#D93030` crimson red, `#111111` ink. Keep **every** asset — including the contribution snake and Web OS — strictly inside this palette.
- Preserve the distressed **Happy Mac** computer illustration (`assets/raw/happy_mac_punk.jpg`) inside the hero window and Web OS.
- Use Nano Banana plates (`assets/raw/*.jpg`) for tactile paper/tape/pin/icon textures; render all readable text, window chrome, tool pills, and clickable cards with crisp Pillow/SVG vector geometry.
- Keep `README.md` side-by-side pairs at `width="48%"` (inline HTML whitespace wraps `49%` pairs on narrow screens).

## Critical Gotchas

- **Alpha cutouts**: Use `border_flood_alpha()` (flood-fill from image edges) so cream interiors inside the Happy Mac, icons, and mascot stay opaque.
- **GIF size budget**: Save animated GIFs with a **shared 64-color palette**, `optimize=True`, and **`disposal=1`** (`disposal=2` bloats `header.gif` from `~190 KB` to `5+ MB`). Keep each GIF under `350 KB`.
- **GitHub `camo` SVG safety**: XML-escape all interpolated text; skip `<foreignObject>`, `<script>`, `<style>`, `<filter>`, and external URL fetches inside `assets/*.svg`.
- **Motion restraint**: Aim for calm, rhythmic 2–5s loops (`about.gif`, `tools.gif`, `upto.gif`, `snake.svg`, SVG cursor/arrow/star nudges) — cohesive editorial motion without strobe effects.
- **Web OS (`docs/`)**: Zero-build vanilla HTML/CSS/JS served from GitHub Pages (`/docs`). Keep all paths relative to `docs/` (`./data/...`, `./media/...`) so `/ur-sriram/` subpath hosting works cleanly.

## Verification Bar

Run before pushing changes:

1. `python scripts/build_snake.py` (when snake or contribution schema changes)
2. `python scripts/build_readme.py` (when copy, layout, GIFs, SVGs, or `docs/` assets change)
3. Parse every `assets/*.svg` via `xml.etree.ElementTree.parse`, confirm every `README.md` `src=` path exists on disk with zero absolute paths, and verify `docs/` renders in Chromium with zero console errors or broken images.
