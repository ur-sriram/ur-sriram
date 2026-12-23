# AGENTS.md

Repo guide for AI coding agents editing `ur-sriram/ur-sriram`.

## Source of Truth & Automation

- **`profile.json`** holds user-editable copy (`_edit_me`), tech stack, project cards, social links, palette, and Web OS URL. Keep `_edit_me` copy untouched during automated runs.
- **`scripts/update_stats.py --fetch`** (stdlib only, `privacy: PUBLIC`) pulls **all** live metrics (`stars`, `contribs`, `repos`, `followers`, `commits`, `prs`, `issues`, `archive`, language breakdown, streaks, peak day) into `assets/stats.json`, `assets/contributions.json`, `docs/data/*.json`, and only the dynamic fields (`stats`, `archive`, `projects.items[*].stars`) inside `profile.json`.
- **`scripts/build_snake.py`** (stdlib only) generates `assets/snake.svg` from `assets/contributions.json`.
- **`scripts/build_readme.py`** (Pillow + NumPy; resolves Windows and Linux `DejaVu`/`Liberation` fonts automatically):
  - Full rebuild: `python scripts/build_readme.py`
  - CI fast refresh (skips unchanged `about.gif`/`tools.gif`/`upto.gif`): `python scripts/build_readme.py --ci-stats`
- **`.github/workflows/auto-update.yml`** runs daily (`02:17 UTC` + `workflow_dispatch`), refreshes **all** stats, hero rolling slot dials (`assets/header.gif`), project star badges, `assets/snake.svg`, `assets/footer-stamp.svg`, `docs/data/*`, and `README.md` archive table, committing `[skip ci]` only when files change.

## Locked Visual Contract

- Palette: `#141414` charcoal photocopy, `#EFE9DC` / `#F4EFE4` aged cream, `#D7CCB4` masking tape, `#E5F344` acid lime, `#D93030` crimson red (final odometer digit), `#111111` ink. Keep every README asset, snake, slot dial, and Web OS screen strictly in this palette with zero third-party watermarks.
- Preserve the distressed **Happy Mac** illustration (`assets/raw/happy_mac_punk.jpg`) and mechanical **slot-dial odometer bezel** (`assets/raw/slot_dial_bezel.jpg`) inside the first OS window (`header.gif` + Web OS `Welcome to Macintosh`).
- Place `assets/snake.svg` at the **end** of `README.md` (just above `assets/footer-stamp.svg`) and at the bottom of the Web OS default layout.
- Keep `README.md` side-by-side pairs at `width="48%"` (inline HTML whitespace wraps `49%` on narrow screens).

## Critical Gotchas

- **Alpha cutouts**: Use `border_flood_alpha()` (edge flood-fill) so cream interiors inside the Happy Mac, icons, and mascot stay opaque.
- **GIF budget**: Save animated GIFs with shared **64-color palette**, `optimize=True`, **`disposal=1`** (`disposal=2` balloons GIFs to 5+ MB). Budgets: `header.gif <= 360 KB`, `about.gif <= 220 KB`, `tools.gif <= 380 KB`, `upto.gif <= 220 KB`.
- **GitHub `camo` SVG safety**: XML-escape all interpolated text; skip `<foreignObject>`, `<script>`, `<style>`, `<filter>`, and external fetches inside `assets/*.svg`.
- **Web OS (`docs/`)**: Zero-build vanilla HTML/CSS/JS served from GitHub Pages (`/docs`). Keep paths relative (`./data/...`, `./media/...`). Guard keyboard handlers so typing in `Terminal.exe`, `Notes.txt`, or `Ctrl+K` launcher never hijacks `Snake.exe`. Wrap `localStorage` access in `try/catch`.

## Verification Bar

1. `python scripts/update_stats.py --fetch` (or offline with cached JSON)
2. `python scripts/build_snake.py`
3. `python scripts/build_readme.py`
4. Parse every `assets/*.svg` via `xml.etree.ElementTree.parse`, confirm every `README.md` `src=` exists, confirm GIF byte budgets, and verify `docs/` renders cleanly in Chromium with zero console errors or broken images.
