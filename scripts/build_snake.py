#!/usr/bin/env python3
"""
Editorial-Punk System 6 Contribution Snake SVG generator (Python stdlib only).

Fetches (optional `--fetch`) the live 53x7 GitHub contribution calendar for
`ur-sriram`, computes a smooth BFS shortest-path snake hunting every active
contribution cell in our locked zine palette, and emits:
  - assets/snake.svg             (crisp SMIL-animated System 6 Contributions.exe)
  - assets/contributions.json    (with `--fetch`)
  - docs/data/contributions.json (synced when docs/data/ exists)
  - assets/footer-stamp.svg      (optional `--update-footer` patches live count)
"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import subprocess
import urllib.request
from collections import deque
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"
CONTRIB_PATH = ASSETS_DIR / "contributions.json"
DOCS_CONTRIB_PATH = ROOT / "docs" / "data" / "contributions.json"
PROFILE_PATH = ROOT / "profile.json"
FOOTER_PATH = ASSETS_DIR / "footer-stamp.svg"
OUT_SVG = ASSETS_DIR / "snake.svg"

USERNAME = "ur-sriram"
GRAPHQL_URL = "https://api.github.com/graphql"
QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
            contributionLevel
          }
        }
      }
    }
  }
}
""".strip()

LEVEL_RANK = {
    "NONE": 0,
    "FIRST_QUARTILE": 1,
    "SECOND_QUARTILE": 2,
    "THIRD_QUARTILE": 3,
    "FOURTH_QUARTILE": 4,
}


def esc(text: str) -> str:
    return html.escape(str(text), quote=True)


def get_token() -> str | None:
    tok = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if tok:
        return tok.strip()
    try:
        out = subprocess.check_output(["gh", "auth", "token"], text=True, stderr=subprocess.DEVNULL).strip()
        return out or None
    except Exception:
        return None


def fetch_calendar(username: str) -> dict:
    token = get_token()
    if not token:
        raise RuntimeError("No GITHUB_TOKEN/GH_TOKEN available and `gh auth token` returned empty.")
    payload = json.dumps({"query": QUERY, "variables": {"login": username}}).encode("utf-8")
    req = urllib.request.Request(
        GRAPHQL_URL,
        data=payload,
        method="POST",
        headers={
            "Authorization": f"bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": f"{username}-profile-snake",
        },
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    if body.get("errors"):
        raise RuntimeError(f"GraphQL errors: {body['errors']}")
    cal = body["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    return {
        "username": username,
        "totalContributions": cal["totalContributions"],
        "updatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "weeks": cal["weeks"],
    }


def load_or_fetch(do_fetch: bool) -> dict:
    if do_fetch:
        data = fetch_calendar(USERNAME)
        ASSETS_DIR.mkdir(parents=True, exist_ok=True)
        CONTRIB_PATH.write_text(json.dumps(data, indent=2), encoding="utf-8")
    else:
        data = json.loads(CONTRIB_PATH.read_text(encoding="utf-8"))

    if DOCS_CONTRIB_PATH.parent.exists():
        DOCS_CONTRIB_PATH.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return data


def bfs_path(
    start: tuple[int, int],
    goal: tuple[int, int],
    cols: int,
    rows: int,
    blocked: set[tuple[int, int]],
) -> list[tuple[int, int]]:
    """Shortest Manhattan path avoiding snake body (falls back to direct step if boxed in)."""
    if start == goal:
        return [start]
    q = deque([start])
    prev: dict[tuple[int, int], tuple[int, int] | None] = {start: None}
    while q:
        cx, cy = q.popleft()
        if (cx, cy) == goal:
            break
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = cx + dx, cy + dy
            if 0 <= nx < cols and 0 <= ny < rows and (nx, ny) not in prev:
                if (nx, ny) == goal or (nx, ny) not in blocked:
                    prev[(nx, ny)] = (cx, cy)
                    q.append((nx, ny))

    if goal not in prev:
        # Direct Manhattan fallback (never stalls)
        path = [start]
        cx, cy = start
        gx, gy = goal
        while cx != gx:
            cx += 1 if gx > cx else -1
            path.append((cx, cy))
        while cy != gy:
            cy += 1 if gy > cy else -1
            path.append((cx, cy))
        return path

    out = []
    cur: tuple[int, int] | None = goal
    while cur is not None:
        out.append(cur)
        cur = prev[cur]
    out.reverse()
    return out


def compute_snake_route(weeks: list[dict]) -> tuple[list[tuple[int, int]], dict[tuple[int, int], int], int, int]:
    """Compute snake path eating every active day, sorted nearest-first within ascending level."""
    cols = len(weeks)
    rows = 7
    active: list[tuple[int, int, int]] = []  # (col, row, rank)
    for c, w in enumerate(weeks):
        for r, d in enumerate(w.get("contributionDays", [])[:7]):
            rank = LEVEL_RANK.get(d.get("contributionLevel", "NONE"), 0)
            if rank > 0:
                active.append((c, r, rank))

    start = (0, 3)
    route: list[tuple[int, int]] = [start]
    eat_step: dict[tuple[int, int], int] = {}

    if not active:
        # Idle patrol across center row if calendar is empty
        for x in range(1, cols):
            route.append((x, 3))
        for x in range(cols - 2, -1, -1):
            route.append((x, 3))
        return route, eat_step, cols, rows

    remaining = {(c, r): rank for c, r, rank in active}
    cur = start
    while remaining:
        # Prefer lower intensity first, then closest Manhattan distance (mirrors classic snake progression)
        nxt = min(
            remaining.keys(),
            key=lambda p: (remaining[p] * 18 + abs(p[0] - cur[0]) + abs(p[1] - cur[1])),
        )
        tail_block = set(route[-4:-1])
        seg = bfs_path(cur, nxt, cols, rows, tail_block)
        for step_pt in seg[1:]:
            route.append(step_pt)
            if step_pt in remaining:
                eat_step[step_pt] = len(route) - 1
                remaining.pop(step_pt)
        cur = nxt

    # Short victory exit sweep to right edge so the loop breathes before resetting
    last_x, last_y = route[-1]
    exit_target = (min(cols - 1, last_x + 4), last_y)
    for step_pt in bfs_path(route[-1], exit_target, cols, rows, set())[1:]:
        route.append(step_pt)

    return route, eat_step, cols, rows


def keyframe_vals(values: list[str], times: list[float], max_points: int = 160) -> tuple[str, str]:
    """Compress uniform keyframes cleanly if route gets very long (keeps SVG compact)."""
    n = len(values)
    if n <= max_points:
        return ";".join(values), ";".join(f"{t:.4f}" for t in times)
    idxs = [round(i * (n - 1) / (max_points - 1)) for i in range(max_points)]
    return (
        ";".join(values[i] for i in idxs),
        ";".join(f"{times[i]:.4f}" for i in idxs),
    )


def build_snake_svg(cal: dict, cfg: dict, out_path: Path) -> None:
    weeks = cal.get("weeks", [])
    total = int(cal.get("totalContributions", 0))
    colors = cfg.get("cell_colors", {
        "NONE": "#E2D9C6",
        "FIRST_QUARTILE": "#B5AB96",
        "SECOND_QUARTILE": "#D93030",
        "THIRD_QUARTILE": "#E5F344",
        "FOURTH_QUARTILE": "#141414",
    })
    snake_fill = cfg.get("snake_fill", "#E5F344")
    snake_stroke = cfg.get("snake_stroke", "#111111")
    snake_accent = cfg.get("snake_accent", "#D93030")
    win_title = cfg.get("window_title", "Contributions.exe")
    dur = float(cfg.get("loop_seconds", 15.0))

    route, eat_step, cols, rows = compute_snake_route(weeks)
    steps = max(1, len(route) - 1)
    active_count = len(eat_step)

    # Layout inside 900x246 editorial-punk System 6 window
    W, H = 900, 246
    grid_x0 = 56
    grid_y0 = 66
    pitch = 15
    cell = 11.5
    grid_w = cols * pitch - (pitch - cell)
    if grid_x0 + grid_w > 860:
        pitch = 14
        cell = 10.8
        grid_x0 = int((W - cols * pitch) / 2)

    def cell_xy(c: int, r: int) -> tuple[float, float]:
        return (grid_x0 + c * pitch, grid_y0 + r * pitch)

    # Progress bar geometry (bottom of window, styled after zine ink aesthetic)
    pb_x = grid_x0
    pb_y = grid_y0 + rows * pitch + 20
    pb_w = min(580, int(cols * pitch - 210))
    pb_h = 14

    # Draw contribution cells (with flash + eat disappear animation!)
    cell_els: list[str] = []
    for c, w in enumerate(weeks):
        for r, d in enumerate(w.get("contributionDays", [])[:7]):
            lvl = d.get("contributionLevel", "NONE")
            fill = colors.get(lvl, colors["NONE"])
            cx, cy = cell_xy(c, r)
            stroke = "#111111" if lvl == "THIRD_QUARTILE" else ("#C6BDAA" if lvl == "NONE" else "#111111")
            sw = "1" if lvl in ("NONE", "FIRST_QUARTILE") else "1.2"
            if (c, r) in eat_step:
                t_eat = eat_step[(c, r)] / steps
                t_pre = max(0.0, t_eat - 0.008)
                t_flash = min(0.992, t_eat + 0.012)
                t_end = min(0.996, t_eat + 0.03)
                cell_els.append(
                    f'  <rect x="{cx:.1f}" y="{cy:.1f}" width="{cell:.1f}" height="{cell:.1f}" rx="2" fill="{fill}" stroke="{stroke}" stroke-width="{sw}">'
                    f'<animate attributeName="fill" values="{fill};{fill};#E5F344;{colors["NONE"]};{colors["NONE"]}" '
                    f'keyTimes="0;{t_pre:.4f};{t_eat:.4f};{t_flash:.4f};1" dur="{dur:.1f}s" repeatCount="indefinite" calcMode="discrete"/>'
                    f'<animate attributeName="stroke" values="{stroke};{stroke};#111111;#C6BDAA;#C6BDAA" '
                    f'keyTimes="0;{t_pre:.4f};{t_eat:.4f};{t_end:.4f};1" dur="{dur:.1f}s" repeatCount="indefinite" calcMode="discrete"/>'
                    f'</rect>'
                )
            else:
                cell_els.append(
                    f'  <rect x="{cx:.1f}" y="{cy:.1f}" width="{cell:.1f}" height="{cell:.1f}" rx="2" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'
                )

    # Progress bar growing segments synced to eat times
    sorted_eats = sorted(eat_step.items(), key=lambda kv: kv[1])
    pb_times = ["0.0000"]
    pb_widths = ["0.0"]
    for idx, (_pt, st) in enumerate(sorted_eats, start=1):
        t = st / steps
        pb_times.append(f"{t:.4f}")
        pb_widths.append(f"{(idx / max(1, active_count)) * pb_w:.1f}")
    pb_times.append("0.9800")
    pb_widths.append(f"{pb_w:.1f}")
    pb_times.append("1.0000")
    pb_widths.append(f"{pb_w:.1f}")

    # Snake segments (head + 5 trailing ink/lime segments)
    seg_specs = [
        (0, 12.8, snake_fill, True),
        (1, 10.6, snake_accent, False),
        (2, 9.8, snake_fill, False),
        (3, 9.0, "#141414", False),
        (4, 8.2, snake_fill, False),
        (5, 7.2, "#141414", False),
    ]
    raw_times = [i / steps for i in range(len(route))]
    snake_els: list[str] = []
    # Draw tail first so head sits cleanly on top
    for lag, sz, sfill, is_head in reversed(seg_specs):
        offset = (cell - sz) / 2.0
        xs = []
        ys = []
        for i in range(len(route)):
            pt = route[max(0, i - lag)]
            px, py = cell_xy(pt[0], pt[1])
            xs.append(f"{px + offset:.1f}")
            ys.append(f"{py + offset:.1f}")
        x_vals, kt_vals = keyframe_vals(xs, raw_times)
        y_vals, _ = keyframe_vals(ys, raw_times)
        if is_head:
            eye_xs = [f"{float(x) + 2.8:.1f}" for x in x_vals.split(";")]
            eye_xs2 = [f"{float(x) + 7.8:.1f}" for x in x_vals.split(";")]
            eye_ys = [f"{float(y) + 3.6:.1f}" for y in y_vals.split(";")]
            snake_els.append(
                f'  <rect width="{sz:.1f}" height="{sz:.1f}" rx="3" fill="{sfill}" stroke="{snake_stroke}" stroke-width="1.6">'
                f'<animate attributeName="x" values="{x_vals}" keyTimes="{kt_vals}" dur="{dur:.1f}s" repeatCount="indefinite"/>'
                f'<animate attributeName="y" values="{y_vals}" keyTimes="{kt_vals}" dur="{dur:.1f}s" repeatCount="indefinite"/>'
                f'</rect>'
            )
            for ex_vals in (";".join(eye_xs), ";".join(eye_xs2)):
                snake_els.append(
                    f'  <rect width="2.2" height="3.2" fill="#111111">'
                    f'<animate attributeName="x" values="{ex_vals}" keyTimes="{kt_vals}" dur="{dur:.1f}s" repeatCount="indefinite"/>'
                    f'<animate attributeName="y" values="{";".join(eye_ys)}" keyTimes="{kt_vals}" dur="{dur:.1f}s" repeatCount="indefinite"/>'
                    f'<animate attributeName="height" values="3.2;3.2;0.7;3.2" keyTimes="0;0.9;0.93;1" dur="3.6s" repeatCount="indefinite"/>'
                    f'</rect>'
                )
        else:
            snake_els.append(
                f'  <rect width="{sz:.1f}" height="{sz:.1f}" rx="2.4" fill="{sfill}" stroke="{snake_stroke}" stroke-width="1.3">'
                f'<animate attributeName="x" values="{x_vals}" keyTimes="{kt_vals}" dur="{dur:.1f}s" repeatCount="indefinite"/>'
                f'<animate attributeName="y" values="{y_vals}" keyTimes="{kt_vals}" dur="{dur:.1f}s" repeatCount="indefinite"/>'
                f'</rect>'
            )

    # Legend swatches on right of progress bar (editorial zine palette)
    leg_x = pb_x + pb_w + 34
    leg_y = pb_y + 1
    leg_order = [
        ("NONE", colors["NONE"], "#C6BDAA"),
        ("FIRST_QUARTILE", colors["FIRST_QUARTILE"], "#111111"),
        ("SECOND_QUARTILE", colors["SECOND_QUARTILE"], "#111111"),
        ("THIRD_QUARTILE", colors["THIRD_QUARTILE"], "#111111"),
        ("FOURTH_QUARTILE", colors["FOURTH_QUARTILE"], "#111111"),
    ]
    leg_els = [f'  <text x="{leg_x}" y="{leg_y + 10}" font-size="10" font-weight="700" fill="#4A463E">LESS</text>']
    sx = leg_x + 34
    for _lvl, col, st in leg_order:
        leg_els.append(f'  <rect x="{sx}" y="{leg_y}" width="11" height="11" rx="2" fill="{col}" stroke="{st}" stroke-width="1.1"/>')
        sx += 15
    leg_els.append(f'  <text x="{sx + 3}" y="{leg_y + 10}" font-size="10" font-weight="700" fill="#4A463E">MORE</text>')

    title_str = esc(f"{win_title}  -  {total} contributions ({active_count} active days)")
    status_label = esc(f"AUTO-SYNC // {cal.get('updatedAt', 'LIVE')}")

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="'Cascadia Mono', Consolas, 'Courier New', monospace">
  <defs>
    <pattern id="snk-dot" width="6" height="6" patternUnits="userSpaceOnUse">
      <rect width="6" height="6" fill="#141414"/>
      <rect width="1" height="1" fill="#2E2C28"/>
    </pattern>
    <pattern id="snk-str" width="4" height="3" patternUnits="userSpaceOnUse">
      <rect width="4" height="3" fill="#EFE9DC"/>
      <rect width="4" height="1" fill="#1A1A1A"/>
    </pattern>
    <pattern id="snk-hatch" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
      <rect width="8" height="8" fill="{snake_accent}"/>
      <rect width="3" height="8" fill="{snake_fill}"/>
    </pattern>
  </defs>
  <rect width="{W}" height="{H}" fill="url(#snk-dot)"/>
  <!-- Torn editorial-punk corner strips behind window -->
  <polygon points="10,208 42,202 84,209 138,203 188,208 232,203 236,228 190,224 128,230 68,225 14,228" fill="{snake_fill}"/>
  <polygon points="658,12 710,8 766,13 822,7 878,12 886,32 820,28 740,33 662,27" fill="{snake_accent}"/>
  <!-- Hard offset shadow -->
  <rect x="29" y="27" width="852" height="196" fill="#090909"/>
  <!-- Aged cream System 6 window -->
  <rect x="24" y="22" width="852" height="196" fill="#EFE9DC" stroke="#111111" stroke-width="2.4"/>
  <!-- Striped title bar -->
  <rect x="26" y="24" width="848" height="22" fill="url(#snk-str)"/>
  <line x1="24" y1="46" x2="876" y2="46" stroke="#111111" stroke-width="2"/>
  <rect x="244" y="24" width="412" height="22" fill="#EFE9DC"/>
  <text x="450" y="39" font-size="11.5" font-weight="700" text-anchor="middle" fill="#111111">{title_str}</text>
  <!-- Close & zoom boxes -->
  <rect x="34" y="29" width="12" height="12" fill="#EFE9DC" stroke="#111111" stroke-width="1.8"/>
  <rect x="854" y="29" width="12" height="12" fill="#EFE9DC" stroke="#111111" stroke-width="1.8"/>
  <rect x="857" y="32" width="6" height="6" fill="none" stroke="#111111" stroke-width="1"/>
  <!-- Masking tape pieces -->
  <polygon points="44,10 132,18 128,34 40,24" fill="#D7CCB4" opacity="0.9"/>
  <polygon points="780,206 862,214 858,230 774,221" fill="#D7CCB4" opacity="0.9"/>
  <!-- Subtle live status indicator -->
  <circle cx="58" cy="56" r="3" fill="{snake_accent}">
    <animate attributeName="opacity" values="1;0.25;1" dur="1.8s" repeatCount="indefinite"/>
  </circle>
  <text x="66" y="59" font-size="9.5" font-weight="700" fill="#4A463E">{status_label}</text>
  <text x="842" y="59" font-size="9.5" font-weight="700" text-anchor="end" fill="#111111">SNAKE // {active_count} TARGETS</text>
  <!-- Contribution grid -->
{chr(10).join(cell_els)}
  <!-- Animated Snake -->
{chr(10).join(snake_els)}
  <!-- Progress bar (zine crimson -> lime stripe) -->
  <rect x="{pb_x + 2}" y="{pb_y + 2}" width="{pb_w}" height="{pb_h}" rx="3" fill="#111111"/>
  <rect x="{pb_x}" y="{pb_y}" width="{pb_w}" height="{pb_h}" rx="3" fill="#E2D9C6" stroke="#111111" stroke-width="1.6"/>
  <rect x="{pb_x + 1}" y="{pb_y + 1}" width="0" height="{pb_h - 2}" rx="2" fill="url(#snk-hatch)">
    <animate attributeName="width" values="{';'.join(pb_widths)}" keyTimes="{';'.join(pb_times)}" dur="{dur:.1f}s" repeatCount="indefinite"/>
  </rect>
  <!-- Legend -->
{chr(10).join(leg_els)}
</svg>'''
    out_path.write_text(svg, encoding="utf-8")


def update_footer_contrib_count(cal: dict) -> None:
    if not FOOTER_PATH.exists():
        return
    txt = FOOTER_PATH.read_text(encoding="utf-8")
    total = int(cal.get("totalContributions", 0))
    now_tag = datetime.now(timezone.utc).strftime("%b %Y").upper()
    updated = re.sub(r"\d+\s+CONTRIBS", f"{total} CONTRIBS", txt)
    updated = re.sub(r"[A-Z]{3}\s+\d{4}", now_tag, updated)
    if updated != txt:
        FOOTER_PATH.write_text(updated, encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser(description="Build editorial-punk GitHub contribution snake SVG.")
    ap.add_argument("--fetch", action="store_true", help="Fetch fresh calendar via GitHub GraphQL API.")
    ap.add_argument("--update-footer", action="store_true", help="Patch contrib count & date in footer-stamp.svg.")
    args = ap.parse_args()

    cal = load_or_fetch(do_fetch=args.fetch)
    cfg = {}
    if PROFILE_PATH.exists():
        cfg = json.loads(PROFILE_PATH.read_text(encoding="utf-8")).get("snake", {})

    build_snake_svg(cal, cfg, OUT_SVG)
    if args.update_footer:
        update_footer_contrib_count(cal)

    print(f"[OK] {OUT_SVG.name}: {OUT_SVG.stat().st_size / 1024:.1f} KB ({cal.get('totalContributions', 0)} contributions)")


if __name__ == "__main__":
    main()
