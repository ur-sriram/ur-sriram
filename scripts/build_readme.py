#!/usr/bin/env python3
"""
Hybrid Editorial Punk / Macintosh System 6 README + Web OS Asset Builder.

Reads `profile.json` + Nano Banana plates in `assets/raw/` and emits:
  - assets/header.gif         (900x360 animated hero: blinking Mac, typing line, LED pulse, HD bob, Trash wiggle)
  - assets/about.gif          (900x240 subtle animated About Me.txt: star pulse, sparkle twinkle, scrollbar drift)
  - assets/tools.gif          (900x420 subtle animated Tools.txt: signature acid-lime wave across all pills)
  - assets/upto.gif           (900x258 subtle animated What I'm Up To.txt: bobbing punk smiley, sparkles)
  - assets/launch-os.svg      (900x76 clickable BOOT INTERACTIVE OS banner -> GitHub Pages Web OS)
  - assets/ticker-builds.svg  (900x44 marquee divider with subtle torn-edge pulse)
  - assets/proj-*.svg         (6 clickable 440x176 cards with staggered cursor/star/arrow micro-animations)
  - assets/ticker-connect.svg (900x44 marquee divider with subtle torn-edge pulse)
  - assets/connect-*.svg      (4 clickable 440x156 cards with staggered float/ring/arrow micro-animations)
  - assets/footer-stamp.svg   (900x52 animated EOF colophon with live contrib count)
  - docs/media/* & docs/data/* (clean transparent sprites & JSON synced for GitHub Pages Web OS)
  - README.md                 (clean GitHub-compatible layout + collapsible <details> drawers)
"""

from __future__ import annotations

import argparse
import html
import json
import math
import random
import shutil
from collections import deque
from pathlib import Path
from typing import Iterable

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "assets" / "raw"
ASSETS_DIR = ROOT / "assets"
DOCS_DIR = ROOT / "docs"
DOCS_MEDIA = DOCS_DIR / "media"
DOCS_DATA = DOCS_DIR / "data"
PROFILE_PATH = ROOT / "profile.json"
STATS_PATH = ASSETS_DIR / "stats.json"
CONTRIB_PATH = ASSETS_DIR / "contributions.json"

FONT_DIRS = [
    Path(r"C:\Windows\Fonts"),
    Path("/usr/share/fonts/truetype/dejavu"),
    Path("/usr/share/fonts/truetype/liberation"),
    Path("/usr/share/fonts/truetype/liberation2"),
    Path("/usr/share/fonts/truetype/freefont"),
]
SCALE = 2  # 2x supersampling for crisp typography and ink edges


# ---------------------------------------------------------------------------
# Color & Font Helpers
# ---------------------------------------------------------------------------

def hex_rgb(value: str) -> tuple[int, int, int]:
    h = value.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def hex_rgba(value: str, alpha: int = 255) -> tuple[int, int, int, int]:
    r, g, b = hex_rgb(value)
    return (r, g, b, alpha)


def load_font(candidates: Iterable[str], size: int) -> ImageFont.FreeTypeFont:
    for name in candidates:
        for d in FONT_DIRS:
            fp = d / name
            if fp.exists():
                return ImageFont.truetype(str(fp), size)
    return ImageFont.load_default()


def font_mono_bold(size: float) -> ImageFont.FreeTypeFont:
    return load_font(["consolab.ttf", "courbd.ttf", "DejaVuSansMono-Bold.ttf", "LiberationMono-Bold.ttf"], int(size * SCALE))


def font_mono(size: float) -> ImageFont.FreeTypeFont:
    return load_font(["CascadiaMono.ttf", "consola.ttf", "cour.ttf", "DejaVuSansMono.ttf", "LiberationMono-Regular.ttf"], int(size * SCALE))


def font_display(size: float) -> ImageFont.FreeTypeFont:
    return load_font(["arialbd.ttf", "bahnschrift.ttf", "impact.ttf", "DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf"], int(size * SCALE))


def font_typewriter(size: float) -> ImageFont.FreeTypeFont:
    return load_font(["cour.ttf", "consola.ttf", "DejaVuSansMono.ttf", "LiberationMono-Regular.ttf"], int(size * SCALE))


def save_delta_gif(frames_rgb: list[Image.Image], durations: list[int], out_path: Path, colors: int = 64) -> None:
    """Save compact delta-encoded GIF with pinned brand accent colors (prevents muted red/lime!)."""
    sample = frames_rgb[-1]
    base_colors = max(16, colors - 5)
    master = sample.quantize(colors=base_colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    pal = list(master.getpalette())
    # Pin exact zine palette colors into reserved tail slots so small red digits & LED stay razor-vibrant
    pinned = [(217, 48, 48), (229, 243, 68), (17, 17, 17), (239, 233, 220), (215, 204, 180)]
    for i, (r, g, b) in enumerate(pinned):
        idx = (base_colors + i) * 3
        pal[idx:idx + 3] = [r, g, b]
    master.putpalette(pal)
    q_frames = [f.quantize(palette=master, dither=Image.Dither.NONE) for f in frames_rgb]
    q_frames[0].save(
        out_path,
        save_all=True,
        append_images=q_frames[1:],
        duration=durations,
        loop=0,
        optimize=True,
        disposal=1,
    )


# ---------------------------------------------------------------------------
# Background Removal (Border Flood-Fill keeps Cream Interiors Opaque!)
# ---------------------------------------------------------------------------

def border_flood_alpha(
    img_rgb: Image.Image,
    is_bg_fn,
    feather: float = 0.8,
) -> Image.Image:
    arr = np.asarray(img_rgb.convert("RGB"), dtype=np.int16)
    h, w = arr.shape[:2]
    bg_candidate = is_bg_fn(arr)
    visited = np.zeros((h, w), dtype=bool)
    q: deque[tuple[int, int]] = deque()

    def push(x: int, y: int) -> None:
        if 0 <= x < w and 0 <= y < h and not visited[y, x] and bg_candidate[y, x]:
            visited[y, x] = True
            q.append((x, y))

    for x in range(w):
        push(x, 0)
        push(x, h - 1)
    for y in range(h):
        push(0, y)
        push(w - 1, y)

    while q:
        x, y = q.popleft()
        if x > 0 and not visited[y, x - 1] and bg_candidate[y, x - 1]:
            visited[y, x - 1] = True
            q.append((x - 1, y))
        if x + 1 < w and not visited[y, x + 1] and bg_candidate[y, x + 1]:
            visited[y, x + 1] = True
            q.append((x + 1, y))
        if y > 0 and not visited[y - 1, x] and bg_candidate[y - 1, x]:
            visited[y - 1, x] = True
            q.append((x, y - 1))
        if y + 1 < h and not visited[y + 1, x] and bg_candidate[y + 1, x]:
            visited[y + 1, x] = True
            q.append((x, y + 1))

    alpha = np.where(visited, 0, 255).astype(np.uint8)
    alpha_img = Image.fromarray(alpha, mode="L")
    if feather > 0:
        alpha_img = alpha_img.filter(ImageFilter.GaussianBlur(radius=feather))
        a = np.asarray(alpha_img, dtype=np.float32)
        a = np.clip((a - 90.0) * (255.0 / 150.0), 0, 255).astype(np.uint8)
        alpha_img = Image.fromarray(a, mode="L")

    out = img_rgb.convert("RGBA")
    out.putalpha(alpha_img)
    return out


def trim_alpha(img: Image.Image, pad: int = 2) -> Image.Image:
    bbox = img.getbbox()
    if not bbox:
        return img
    x0, y0, x1, y1 = bbox
    return img.crop((
        max(0, x0 - pad),
        max(0, y0 - pad),
        min(img.width, x1 + pad),
        min(img.height, y1 + pad),
    ))


def is_white_bg(arr: np.ndarray) -> np.ndarray:
    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
    mx = np.maximum(np.maximum(r, g), b)
    mn = np.minimum(np.minimum(r, g), b)
    return (mn > 228) & ((mx - mn) < 22)


def is_dark_bg(arr: np.ndarray) -> np.ndarray:
    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
    mx = np.maximum(np.maximum(r, g), b)
    mn = np.minimum(np.minimum(r, g), b)
    return (mx < 46) & ((mx - mn) < 18)


def remove_interior_dark_holes(rgba: Image.Image, max_val: int = 42) -> Image.Image:
    arr = np.asarray(rgba, dtype=np.int16)
    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
    a = arr[:, :, 3].copy()
    mx = np.maximum(np.maximum(r, g), b)
    mn = np.minimum(np.minimum(r, g), b)
    a[(mx < max_val) & ((mx - mn) < 12)] = 0
    out = rgba.copy()
    out.putalpha(Image.fromarray(a.astype(np.uint8), mode="L").filter(ImageFilter.GaussianBlur(0.5)))
    return out


# ---------------------------------------------------------------------------
# Sprite Kit (Sliced Once from Nano Banana Plates)
# ---------------------------------------------------------------------------

class CollageKit:
    def __init__(self, raw_dir: Path) -> None:
        self.bg_dark = Image.open(raw_dir / "bg_photocopy.jpg").convert("RGB")
        self.paper_cream = Image.open(raw_dir / "paper_cream.jpg").convert("RGB")

        mac_rgb = Image.open(raw_dir / "happy_mac_punk.jpg").convert("RGB")
        mac_rgba = border_flood_alpha(mac_rgb, is_white_bg, feather=0.6)
        mb = mac_rgba.getbbox()
        self.mac_eye_boxes_raw = [(428, 330, 470, 383), (553, 330, 595, 383)]
        self.mac_eye_color = tuple(int(v) for v in np.asarray(mac_rgb)[350, 512])
        self.mac_open = mac_rgba.crop(mb)
        self.mac_offset = (mb[0], mb[1])

        mac_blink = self.mac_open.copy()
        bd = ImageDraw.Draw(mac_blink)
        for ex0, ey0, ex1, ey1 in self.mac_eye_boxes_raw:
            rx0, ry0 = ex0 - mb[0], ey0 - mb[1]
            rx1, ry1 = ex1 - mb[0], ey1 - mb[1]
            bd.rectangle((rx0 - 2, ry0 - 2, rx1 + 2, ry1 + 2), fill=(*self.mac_eye_color, 255))
            mid_y = (ry0 + ry1) // 2 + 12
            bd.rounded_rectangle((rx0 - 4, mid_y - 4, rx1 + 4, mid_y + 4), radius=3, fill=(24, 24, 24, 255))
        self.mac_blink = mac_blink

        # Tiny red/lime LED lit Mac variant
        self.mac_led_lit = self.mac_open.copy()
        ld = ImageDraw.Draw(self.mac_led_lit)
        # LED sits near bottom-right bezel (approx raw x=710, y=738)
        lx, ly = 711 - mb[0], 737 - mb[1]
        ld.rectangle((lx - 5, ly - 5, lx + 6, ly + 6), fill=hex_rgba("#D93030"))

        icons_rgb = Image.open(raw_dir / "desktop_icons.jpg").convert("RGB")
        iw, ih = icons_rgb.size
        self.icon_hd = trim_alpha(border_flood_alpha(icons_rgb.crop((0, 0, iw // 3, ih)), is_white_bg))
        self.icon_folder = trim_alpha(border_flood_alpha(icons_rgb.crop((iw // 3, 0, 2 * iw // 3, ih)), is_white_bg))
        self.icon_trash = trim_alpha(border_flood_alpha(icons_rgb.crop((2 * iw // 3, 0, iw, ih)), is_white_bg))

        mascot_rgb = Image.open(raw_dir / "mascot_punk.jpg").convert("RGB")
        self.mascot = trim_alpha(border_flood_alpha(mascot_rgb, is_white_bg, feather=0.6))

        tp_rgb = Image.open(raw_dir / "tape_pins.jpg").convert("RGB")
        tw, th = tp_rgb.size
        self.tape_a = trim_alpha(border_flood_alpha(tp_rgb.crop((0, 0, tw // 2, th // 2)), is_dark_bg, feather=0.6))
        self.tape_b = trim_alpha(border_flood_alpha(tp_rgb.crop((tw // 2, 0, tw, th // 2)), is_dark_bg, feather=0.6))
        self.pin_h = trim_alpha(remove_interior_dark_holes(border_flood_alpha(tp_rgb.crop((0, th // 2, tw // 2, th)), is_dark_bg, feather=0.5)))
        self.pin_d = trim_alpha(remove_interior_dark_holes(border_flood_alpha(tp_rgb.crop((tw // 2, th // 2, tw, th)), is_dark_bg, feather=0.5)))

        torn_rgb = Image.open(raw_dir / "torn_paper.jpg").convert("RGB")
        rw, rh = torn_rgb.size
        self.torn_lime = trim_alpha(border_flood_alpha(torn_rgb.crop((0, 0, rw, rh // 2)), is_white_bg, feather=0.5))
        self.torn_red = trim_alpha(border_flood_alpha(torn_rgb.crop((0, rh // 2, rw, rh)), is_white_bg, feather=0.5))

        bezel_path = raw_dir / "slot_dial_bezel.jpg"
        if bezel_path.exists():
            bz_rgb = Image.open(bezel_path).convert("RGB")
            self.slot_bezel = trim_alpha(border_flood_alpha(bz_rgb, is_white_bg, feather=0.5))
        else:
            self.slot_bezel = None

    def backdrop(self, w: int, h: int, seed: int = 0) -> Image.Image:
        sw, sh = w * SCALE, h * SCALE
        bw, bh = self.bg_dark.size
        ratio = max(sw / bw, sh / bh)
        resized = self.bg_dark.resize((int(bw * ratio) + 60, int(bh * ratio) + 60), Image.Resampling.LANCZOS)
        rng = random.Random(seed)
        ox = rng.randint(0, max(0, resized.width - sw))
        oy = rng.randint(0, max(0, resized.height - sh))
        crop = resized.crop((ox, oy, ox + sw, oy + sh)).convert("RGBA")
        overlay = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay)
        for _ in range(90):
            px, py = rng.randint(0, sw - 1), rng.randint(0, sh - 1)
            r = rng.randint(1, 2)
            d.ellipse((px, py, px + r, py + r), fill=(239, 233, 220, rng.randint(14, 40)))
        return Image.alpha_composite(crop, overlay)

    def paper_patch(self, w: int, h: int, seed: int = 1) -> Image.Image:
        pw, ph = self.paper_cream.size
        ratio = max(w / pw, h / ph) * 1.15
        resized = self.paper_cream.resize((int(pw * ratio), int(ph * ratio)), Image.Resampling.LANCZOS)
        rng = random.Random(seed)
        ox = rng.randint(0, max(0, resized.width - w))
        oy = rng.randint(0, max(0, resized.height - h))
        return resized.crop((ox, oy, ox + w, oy + h)).convert("RGBA")


# ---------------------------------------------------------------------------
# Collage Drawing Primitives
# ---------------------------------------------------------------------------

def paste_sprite(
    canvas: Image.Image,
    sprite: Image.Image,
    cx: float,
    cy: float,
    width: int | None = None,
    height: int | None = None,
    angle: float = 0.0,
    opacity: float = 1.0,
    shadow: tuple[int, int, int, int] | None = None,
) -> None:
    s = sprite.copy()
    if width is not None and height is None:
        tw = width * SCALE
        th = max(1, int(s.height * (tw / s.width)))
        s = s.resize((tw, th), Image.Resampling.LANCZOS)
    elif height is not None and width is None:
        th = height * SCALE
        tw = max(1, int(s.width * (th / s.height)))
        s = s.resize((tw, th), Image.Resampling.LANCZOS)
    elif width is not None and height is not None:
        s = s.resize((width * SCALE, height * SCALE), Image.Resampling.LANCZOS)

    if angle != 0:
        s = s.rotate(angle, expand=True, resample=Image.Resampling.BICUBIC)
    if opacity < 1.0:
        r, g, b, a = s.split()
        s = Image.merge("RGBA", (r, g, b, a.point(lambda v: int(v * opacity))))

    px = int(cx * SCALE - s.width / 2)
    py = int(cy * SCALE - s.height / 2)
    if shadow is not None:
        dx, dy, blur, alpha = shadow
        sil = Image.new("RGBA", s.size, (0, 0, 0, 0))
        sil.putalpha(s.split()[3].point(lambda v: int(v * (alpha / 255.0))))
        if blur > 0:
            sil = sil.filter(ImageFilter.GaussianBlur(radius=blur * SCALE))
        canvas.alpha_composite(sil, dest=(px + dx * SCALE, py + dy * SCALE))
    canvas.alpha_composite(s, dest=(px, py))


def draw_scrollbar_thumb(canvas: Image.Image, sb_meta: dict, thumb_frac: float) -> None:
    """Repaint only the System 6 scrollbar track + thumb cleanly (for subtle GIF drift)."""
    d = ImageDraw.Draw(canvas)
    sx0, x1, top_y, bot_y = sb_meta["sx0"], sb_meta["x1"], sb_meta["top_y"], sb_meta["bot_y"]
    bw = 2 * SCALE
    track_h = bot_y - top_y
    track_w = x1 - sx0 - bw
    if track_w <= 0 or track_h <= 0:
        return
    track = Image.new("RGBA", (track_w, track_h), (235, 229, 214, 255))
    tarr = np.asarray(track).copy()
    yy, xx = np.indices((tarr.shape[0], tarr.shape[1]))
    tarr[((xx // SCALE + yy // SCALE) % 2) == 0] = [132, 126, 114, 255]
    canvas.alpha_composite(Image.fromarray(tarr, mode="RGBA"), dest=(sx0 + bw, top_y))
    thumb_h = 34 * SCALE
    avail = max(0, track_h - thumb_h)
    ty = top_y + int(avail * thumb_frac)
    d.rectangle((sx0, ty, x1, ty + thumb_h), fill=hex_rgba("#EFE9DC"), outline=hex_rgba("#111111"), width=bw)


def draw_mac_window(
    canvas: Image.Image,
    kit: CollageKit,
    box: tuple[int, int, int, int],
    title: str,
    with_scrollbar: bool = False,
    thumb_frac: float = 0.16,
    seed: int = 7,
) -> tuple[tuple[int, int, int, int], dict | None]:
    x0, y0, x1, y1 = [v * SCALE for v in box]
    ww, wh = x1 - x0, y1 - y0
    d = ImageDraw.Draw(canvas)

    so = 5 * SCALE
    d.rectangle((x0 + so, y0 + so, x1 + so, y1 + so), fill=(8, 8, 8, 255))

    paper = kit.paper_patch(ww, wh, seed=seed)
    pd = ImageDraw.Draw(paper)
    rng = random.Random(seed + 100)
    for _ in range(3):
        lx = rng.choice([rng.randint(18, 90), rng.randint(ww - 110, max(ww - 30, 120))])
        ly = rng.randint(58, max(70, wh - 24))
        pd.line((lx, ly, lx + rng.randint(12, 34), ly + rng.randint(-6, 6)), fill=(160, 152, 138, 22), width=1)
    canvas.alpha_composite(paper, dest=(x0, y0))

    bw = 2 * SCALE
    d.rectangle((x0, y0, x1, y1), outline=hex_rgba("#111111"), width=bw)

    tb_h = 22 * SCALE
    tb_y1 = y0 + tb_h
    for sy in range(y0 + 4 * SCALE, tb_y1 - 2 * SCALE, 3 * SCALE):
        d.line((x0 + 4 * SCALE, sy, x1 - 4 * SCALE, sy), fill=hex_rgba("#1A1A1A"), width=SCALE)
    d.line((x0, tb_y1, x1, tb_y1), fill=hex_rgba("#111111"), width=bw)

    tf = font_mono_bold(12)
    tw = d.textbbox((0, 0), title, font=tf)[2]
    cx = (x0 + x1) // 2
    pad_x = 10 * SCALE
    d.rectangle((cx - tw // 2 - pad_x, y0 + 2 * SCALE, cx + tw // 2 + pad_x, tb_y1 - 2 * SCALE), fill=hex_rgba("#EFE9DC"))
    d.text((cx, y0 + tb_h // 2 + 1), title, font=tf, fill=hex_rgba("#111111"), anchor="mm")

    cb = 12 * SCALE
    cy = y0 + (tb_h - cb) // 2
    d.rectangle((x0 + 10 * SCALE, cy, x0 + 10 * SCALE + cb, cy + cb), fill=hex_rgba("#EFE9DC"), outline=hex_rgba("#111111"), width=bw)
    zx = x1 - 10 * SCALE - cb
    d.rectangle((zx, cy, zx + cb, cy + cb), fill=hex_rgba("#EFE9DC"), outline=hex_rgba("#111111"), width=bw)
    d.rectangle((zx + 3 * SCALE, cy + 3 * SCALE, zx + cb - 3 * SCALE, cy + cb - 3 * SCALE), outline=hex_rgba("#111111"), width=SCALE)

    content_x1 = x1 - bw
    sb_meta = None
    if with_scrollbar:
        sb_w = 18 * SCALE
        sx0 = x1 - sb_w
        d.line((sx0, tb_y1, sx0, y1), fill=hex_rgba("#111111"), width=bw)
        ah = 17 * SCALE
        amx = (sx0 + x1) // 2
        d.rectangle((sx0, tb_y1, x1, tb_y1 + ah), fill=hex_rgba("#EFE9DC"), outline=hex_rgba("#111111"), width=bw)
        d.polygon([(amx, tb_y1 + 4 * SCALE), (amx - 5 * SCALE, tb_y1 + 12 * SCALE), (amx + 5 * SCALE, tb_y1 + 12 * SCALE)], fill=hex_rgba("#111111"))
        d.rectangle((sx0, y1 - ah, x1, y1), fill=hex_rgba("#EFE9DC"), outline=hex_rgba("#111111"), width=bw)
        d.polygon([(amx, y1 - 4 * SCALE), (amx - 5 * SCALE, y1 - 12 * SCALE), (amx + 5 * SCALE, y1 - 12 * SCALE)], fill=hex_rgba("#111111"))
        sb_meta = {"sx0": sx0, "x1": x1, "top_y": tb_y1 + ah, "bot_y": y1 - ah}
        draw_scrollbar_thumb(canvas, sb_meta, thumb_frac)
        content_x1 = sx0

    return (x0 + bw, tb_y1 + bw, content_x1, y1 - bw), sb_meta


def draw_star(draw: ImageDraw.ImageDraw, cx: float, cy: float, r: float, filled: bool = False, width: int = 2, color: str = "#111111") -> None:
    pts = []
    for i in range(10):
        ang = math.radians(-90 + i * 36)
        rad = r * SCALE if i % 2 == 0 else r * 0.42 * SCALE
        pts.append((cx * SCALE + math.cos(ang) * rad, cy * SCALE + math.sin(ang) * rad))
    if filled:
        draw.polygon(pts, fill=hex_rgba(color))
    else:
        draw.polygon(pts, outline=hex_rgba(color), width=width * SCALE)


def draw_sparkle(draw: ImageDraw.ImageDraw, cx: float, cy: float, r: float, color: str = "#111111") -> None:
    s = r * SCALE
    c = s * 0.24
    x, y = cx * SCALE, cy * SCALE
    draw.polygon([(x, y - s), (x + c, y - c), (x + s, y), (x + c, y + c), (x, y + s), (x - c, y + c), (x - s, y), (x - c, y - c)], fill=hex_rgba(color))


def draw_scribble_arrow(draw: ImageDraw.ImageDraw, p0: tuple[float, float], p1: tuple[float, float], color: str = "#111111") -> None:
    x0, y0, x1, y1 = p0[0] * SCALE, p0[1] * SCALE, p1[0] * SCALE, p1[1] * SCALE
    draw.line((x0, y0, x1, y1), fill=hex_rgba(color), width=2 * SCALE)
    ang = math.atan2(y1 - y0, x1 - x0)
    hl = 9 * SCALE
    for da in (2.6, -2.6):
        draw.line((x1, y1, x1 + math.cos(ang + da) * hl, y1 + math.sin(ang + da) * hl), fill=hex_rgba(color), width=2 * SCALE)


def draw_sharpie_squiggle(draw: ImageDraw.ImageDraw, x: float, y: float, w: float, amp: float = 5, loops: int = 7, color: str = "#111111") -> None:
    pts = []
    steps = loops * 2
    for i in range(steps + 1):
        pts.append(((x + (w * i / steps)) * SCALE, (y + (amp if i % 2 == 1 else -amp) * (0.7 + 0.3 * math.sin(i))) * SCALE))
    draw.line(pts, fill=hex_rgba(color), width=int(2.2 * SCALE), joint="curve")


def draw_category_icon(draw: ImageDraw.ImageDraw, kind: str, x: float, y: float) -> None:
    sx, sy = x * SCALE, y * SCALE
    tab_pts = [(sx, sy + 4 * SCALE), (sx, sy), (sx + 12 * SCALE, sy), (sx + 15 * SCALE, sy + 4 * SCALE), (sx + 30 * SCALE, sy + 4 * SCALE), (sx + 30 * SCALE, sy + 24 * SCALE), (sx, sy + 24 * SCALE)]
    draw.polygon(tab_pts, fill=hex_rgba("#F4EFE4"), outline=hex_rgba("#111111"), width=int(1.8 * SCALE))
    cx, cy, ink, lw = sx + 15 * SCALE, sy + 14 * SCALE, hex_rgba("#111111"), max(2, int(1.6 * SCALE))
    if kind == "code":
        draw.line((cx - 5 * SCALE, cy - 3 * SCALE, cx - 8 * SCALE, cy, cx - 5 * SCALE, cy + 3 * SCALE), fill=ink, width=lw)
        draw.line((cx + 5 * SCALE, cy - 3 * SCALE, cx + 8 * SCALE, cy, cx + 5 * SCALE, cy + 3 * SCALE), fill=ink, width=lw)
        draw.line((cx + 2 * SCALE, cy - 4 * SCALE, cx - 2 * SCALE, cy + 4 * SCALE), fill=ink, width=lw)
    elif kind == "window":
        draw.rectangle((cx - 7 * SCALE, cy - 5 * SCALE, cx + 7 * SCALE, cy + 5 * SCALE), outline=ink, width=lw)
        draw.line((cx - 7 * SCALE, cy - 2 * SCALE, cx + 7 * SCALE, cy - 2 * SCALE), fill=ink, width=lw)
    elif kind == "gear":
        draw.ellipse((cx - 5 * SCALE, cy - 5 * SCALE, cx + 5 * SCALE, cy + 5 * SCALE), outline=ink, width=lw)
        draw.ellipse((cx - 2 * SCALE, cy - 2 * SCALE, cx + 2 * SCALE, cy + 2 * SCALE), fill=ink)
    elif kind == "db":
        draw.ellipse((cx - 6 * SCALE, cy - 5 * SCALE, cx + 6 * SCALE, cy - 1 * SCALE), outline=ink, width=lw)
        draw.line((cx - 6 * SCALE, cy - 3 * SCALE, cx - 6 * SCALE, cy + 4 * SCALE), fill=ink, width=lw)
        draw.line((cx + 6 * SCALE, cy - 3 * SCALE, cx + 6 * SCALE, cy + 4 * SCALE), fill=ink, width=lw)
        draw.arc((cx - 6 * SCALE, cy + 1 * SCALE, cx + 6 * SCALE, cy + 6 * SCALE), 0, 180, fill=ink, width=lw)
    else:
        draw.rounded_rectangle((cx - 6 * SCALE, cy - 4 * SCALE, cx + 6 * SCALE, cy + 5 * SCALE), radius=2 * SCALE, outline=ink, width=lw)
        draw.ellipse((cx - 3 * SCALE, cy - 1 * SCALE, cx - 1 * SCALE, cy + 1 * SCALE), fill=ink)
        draw.ellipse((cx + 1 * SCALE, cy - 1 * SCALE, cx + 3 * SCALE, cy + 1 * SCALE), fill=ink)
        draw.line((cx, cy - 7 * SCALE, cx, cy - 4 * SCALE), fill=ink, width=lw)


def draw_icon_label_pill(draw: ImageDraw.ImageDraw, cx: float, cy: float, label: str) -> None:
    tf = font_mono_bold(10)
    bb = draw.textbbox((0, 0), label, font=tf)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    pad_x, pad_y = 6 * SCALE, 3 * SCALE
    x0, y0 = cx * SCALE - tw // 2 - pad_x, cy * SCALE - th // 2 - pad_y
    x1, y1 = cx * SCALE + tw // 2 + pad_x, cy * SCALE + th // 2 + pad_y
    draw.rectangle((x0 + 2 * SCALE, y0 + 2 * SCALE, x1 + 2 * SCALE, y1 + 2 * SCALE), fill=hex_rgba("#0B0B0B"))
    draw.rectangle((x0, y0, x1, y1), fill=hex_rgba("#EFE9DC"), outline=hex_rgba("#111111"), width=int(1.2 * SCALE))
    draw.text((cx * SCALE, cy * SCALE), label, font=tf, fill=hex_rgba("#111111"), anchor="mm")


# ---------------------------------------------------------------------------
# Animated Collage GIF Builders (Delta-encoded, 64-color, Balanced Motion)
# ---------------------------------------------------------------------------

def draw_slot_dial_unit(
    canvas: Image.Image,
    kit: CollageKit,
    x0: float,
    y0: float,
    w: float,
    label: str,
    target_val: int,
    wheel_pos: tuple[float, float, float],
    dark: bool = False,
) -> None:
    """Render one Nano Banana riveted odometer bezel with live rolling cylindrical reels."""
    h = w / 1.792
    # Tape header label floating slightly tilted across top edge
    d = ImageDraw.Draw(canvas)
    if kit.slot_bezel is not None:
        paste_sprite(canvas, kit.slot_bezel, x0 + w / 2, y0 + h / 2, width=int(w), shadow=(2, 3, 2, 120))
    else:
        d.rounded_rectangle((x0 * SCALE, y0 * SCALE, (x0 + w) * SCALE, (y0 + h) * SCALE), radius=6 * SCALE, fill=hex_rgba("#1E1E1E"), outline=hex_rgba("#111111"), width=2 * SCALE)

    # Inner slot drum window (measured from slot_dial_bezel.jpg: 17..83% W, 27..70% H)
    sx0 = (x0 + w * 0.165) * SCALE
    sx1 = (x0 + w * 0.835) * SCALE
    sy0 = (y0 + h * 0.275) * SCALE
    sy1 = (y0 + h * 0.705) * SCALE
    slot_w = int(sx1 - sx0)
    slot_h = int(sy1 - sy0)

    d.rectangle((sx0 - SCALE, sy0 - SCALE, sx1 + SCALE, sy1 + SCALE), fill=hex_rgba("#0B0B0B"))

    gap = 2 * SCALE
    reel_w = (slot_w - gap * 2) // 3
    df = font_display(18)

    for ri in range(3):
        rx0 = int(sx0) + ri * (reel_w + gap)
        # Cylindrical paper/dark shading gradient
        reel_img = Image.new("RGBA", (reel_w, slot_h), (0, 0, 0, 255))
        rarr = np.zeros((slot_h, reel_w, 4), dtype=np.uint8)
        for py in range(slot_h):
            t = py / max(1, slot_h - 1)
            curve = math.sin(t * math.pi)  # 0 at top/bottom shadow, 1 at center highlight
            if dark:
                v = int(12 + 32 * curve)
                rarr[py, :, :] = [v, v, v, 255]
            else:
                r = int(146 + 98 * curve)
                g = int(138 + 96 * curve)
                b = int(122 + 94 * curve)
                rarr[py, :, :] = [r, g, b, 255]
        reel_img = Image.fromarray(rarr, mode="RGBA")
        rd = ImageDraw.Draw(reel_img)

        pos = wheel_pos[ri] % 10.0
        base_d = int(math.floor(pos))
        frac = pos - base_d
        is_last = (ri == 2)
        fg = "#D93030" if is_last else ("#EFE9DC" if dark else "#111111")

        # Draw current digit, previous above, next below so vertical roll feels genuinely cylindrical!
        for delta in (-1, 0, 1):
            digit_str = str((base_d + delta) % 10)
            cy = slot_h * 0.5 + (delta - frac) * (slot_h * 0.88)
            rd.text((reel_w / 2, cy + SCALE), digit_str, font=df, fill=hex_rgba(fg), anchor="mm")

        # Subtle horizontal ridge shadow at top/bottom of slot
        canvas.alpha_composite(reel_img, dest=(rx0, int(sy0)))

    # Masking-tape label header pill across top of bezel
    lf = font_mono_bold(9.5)
    lbb = d.textbbox((0, 0), label, font=lf)
    lw, lh = lbb[2] - lbb[0], lbb[3] - lbb[1]
    lcx = (x0 + w / 2) * SCALE
    lcy = (y0 + 3) * SCALE
    pad_x, pad_y = 6 * SCALE, 2.5 * SCALE
    d.polygon([
        (lcx - lw / 2 - pad_x, lcy - lh / 2 - pad_y + SCALE),
        (lcx + lw / 2 + pad_x, lcy - lh / 2 - pad_y - SCALE),
        (lcx + lw / 2 + pad_x - SCALE, lcy + lh / 2 + pad_y - SCALE),
        (lcx - lw / 2 - pad_x - SCALE, lcy + lh / 2 + pad_y + SCALE),
    ], fill=hex_rgba("#D7CCB4"), outline=hex_rgba("#5A5346"), width=SCALE)
    d.text((lcx, lcy), label, font=lf, fill=hex_rgba("#111111"), anchor="mm")


def ease_out_back(t: float) -> float:
    t = max(0.0, min(1.0, t))
    c1 = 1.25
    c3 = c1 + 1.0
    return 1.0 + c3 * ((t - 1.0) ** 3) + c1 * ((t - 1.0) ** 2)


def build_header_gif(profile: dict, kit: CollageKit, out_path: Path) -> None:
    W, H = 900, 442
    ident, pal = profile["identity"], profile["palette"]
    st = profile.get("stats", {})

    base = kit.backdrop(W, H, seed=11)
    d = ImageDraw.Draw(base)

    # Finder menu bar
    bar_h = 28
    base.alpha_composite(kit.paper_patch(W * SCALE, bar_h * SCALE, seed=21), dest=(0, 0))
    d.line((0, bar_h * SCALE, W * SCALE, bar_h * SCALE), fill=hex_rgba("#111111"), width=2 * SCALE)
    ax, ay = 18 * SCALE, 8 * SCALE
    d.ellipse((ax, ay + 3 * SCALE, ax + 9 * SCALE, ay + 12 * SCALE), fill=hex_rgba("#111111"))
    d.ellipse((ax + 5 * SCALE, ay + 3 * SCALE, ax + 14 * SCALE, ay + 12 * SCALE), fill=hex_rgba("#111111"))
    d.line((ax + 7 * SCALE, ay + 4 * SCALE, ax + 10 * SCALE, ay - 1 * SCALE), fill=hex_rgba("#111111"), width=2 * SCALE)
    mf = font_mono_bold(13)
    menu_x = 46
    for item in ("File", "Edit", "View", "Special"):
        d.text((menu_x * SCALE, (bar_h // 2 + 1) * SCALE), item, font=mf, fill=hex_rgba("#111111"), anchor="lm")
        menu_x += len(item) * 9 + 24
    draw_sharpie_squiggle(d, 690, 14, 72, amp=6, loops=6, color="#141414")
    d.ellipse((806 * SCALE, 7 * SCALE, 820 * SCALE, 21 * SCALE), outline=hex_rgba("#111111"), width=int(1.6 * SCALE))
    d.line((813 * SCALE, 14 * SCALE, 813 * SCALE, 10 * SCALE), fill=hex_rgba("#111111"), width=int(1.4 * SCALE))
    d.line((813 * SCALE, 14 * SCALE, 817 * SCALE, 15 * SCALE), fill=hex_rgba("#111111"), width=int(1.4 * SCALE))
    d.text((882 * SCALE, (bar_h // 2 + 1) * SCALE), "Finder", font=mf, fill=hex_rgba("#111111"), anchor="rm")
    paste_sprite(base, kit.tape_a, 455, 22, width=116, angle=-2.5, opacity=0.9, shadow=(1, 2, 2, 90))

    # Torn strips peeking behind taller hero window
    paste_sprite(base, kit.torn_lime, 240, 68, width=250, angle=-2.2, shadow=(2, 3, 2, 130))
    paste_sprite(base, kit.torn_red, 680, 396, width=220, angle=-1.8, shadow=(2, 3, 2, 130))
    paste_sprite(base, kit.torn_lime, 695, 76, width=170, angle=3.0, shadow=(2, 3, 2, 110))

    # Bottom-left Projects folder & side pins
    paste_sprite(base, kit.icon_folder, 54, 368, width=52, shadow=(2, 3, 2, 150))
    draw_icon_label_pill(d, 54, 406, "Projects")
    paste_sprite(base, kit.pin_d, 34, 210, width=50, angle=-16, shadow=(2, 3, 2, 160))
    paste_sprite(base, kit.pin_d, 864, 198, width=44, angle=58, shadow=(2, 3, 2, 160))

    draw_mac_window(base, kit, (108, 48, 766, 404), "Welcome to Macintosh  -  System 6.0.8", with_scrollbar=False, seed=3)
    paste_sprite(base, kit.tape_a, 134, 56, width=102, angle=-32, opacity=0.92, shadow=(1, 2, 2, 100))
    paste_sprite(base, kit.tape_b, 744, 396, width=96, angle=-28, opacity=0.92, shadow=(1, 2, 2, 100))

    d = ImageDraw.Draw(base)
    tx = 282
    greet_font = font_display(39)
    greeting = ident["greeting"]
    parts = greeting.split(" ")
    prefix, name_token = " ".join(parts[:-1]) + " ", parts[-1]
    pw = d.textbbox((0, 0), prefix, font=greet_font)[2]
    nw = d.textbbox((0, 0), name_token, font=greet_font)[2]
    hx0 = tx * SCALE + pw - 4 * SCALE
    hx1 = hx0 + nw + 12 * SCALE
    d.polygon([(hx0, 96 * SCALE), (hx1 + 4 * SCALE, 93 * SCALE), (hx1, 133 * SCALE), (hx0 - 4 * SCALE, 135 * SCALE)], fill=hex_rgba(pal["accent_lime"], 190))
    d.text((tx * SCALE, 85 * SCALE), greeting, font=greet_font, fill=hex_rgba("#111111"), anchor="lt")
    d.text((tx * SCALE, 138 * SCALE), ident["role"], font=font_mono(14.5), fill=hex_rgba("#2B2823"), anchor="lt")
    for dx in range(tx, 738, 8):
        d.line((dx * SCALE, 166 * SCALE, (dx + 4) * SCALE, 166 * SCALE), fill=hex_rgba("#222222"), width=int(1.6 * SCALE))
    draw_scribble_arrow(d, (648, 80), (694, 106), color="#111111")
    draw_sharpie_squiggle(d, 616, 144, 82, amp=3.0, loops=4, color="#141414")
    draw_star(d, 144, 236, 9, filled=False, width=2, color="#111111")
    d.text((tx * SCALE, 188 * SCALE), ">", font=font_mono_bold(14.5), fill=hex_rgba("#111111"), anchor="lt")

    # Subtle divider + LIVE SIGNAL heading right above the 4 mechanical slot dials!
    d.line((132 * SCALE, 252 * SCALE, 738 * SCALE, 252 * SCALE), fill=hex_rgba("#111111"), width=int(1.8 * SCALE))
    d.rectangle((132 * SCALE, 244 * SCALE, 330 * SCALE, 260 * SCALE), fill=hex_rgba("#EFE9DC"))
    d.text((138 * SCALE, 252 * SCALE), "LIVE SIGNAL // AUTO-SYNC", font=font_mono_bold(9.5), fill=hex_rgba("#4A463E"), anchor="lm")
    d.rectangle((622 * SCALE, 244 * SCALE, 744 * SCALE, 260 * SCALE), fill=hex_rgba("#EFE9DC"))
    d.text((738 * SCALE, 252 * SCALE), ident["meta_center"], font=font_mono_bold(9.5), fill=hex_rgba("#111111"), anchor="rm")

    dial_specs = [
        ("Stars", int(st.get("stars", 0)), False),
        ("Contribs", int(st.get("contribs", 0)), True),
        ("Repos", int(st.get("repos", 0)), False),
        ("Followers", int(st.get("followers", 0)), False),
    ]
    dial_w = 140
    dial_gap = 18
    dial_start_x = 129
    dial_y = 278

    tagline = ident["tagline"]
    tag_font = font_typewriter(13)

    # Frame timeline: 18 crisp roll/type frames + 6 calm settled hold frames
    roll_frames = 18
    keyframes = []
    for i in range(roll_frames):
        prog = i / (roll_frames - 1)
        n_chars = min(len(tagline), int(round(prog * len(tagline))))
        keyframes.append((prog, n_chars, i % 2 == 0, "led" if i % 4 < 2 else "open", (i // 2) % 2 == 0, 0.0, -2 if i % 6 < 3 else 0, 85))

    L = len(tagline)
    keyframes.extend([
        (1.0, L, True,  "open",  True,   0.0,  0, 640),
        (1.0, L, False, "blink", False,  0.0, -2, 150),
        (1.0, L, False, "led",   True,   0.0, -2, 520),
        (1.0, L, True,  "open",  False, -5.0,  0, 120),
        (1.0, L, True,  "led",   True,   5.0,  0, 120),
        (1.0, L, True,  "open",  True,   0.0,  0, 720),
        (1.0, L, True,  "blink", True,   0.0,  0, 150),
        (1.0, L, True,  "open",  False,  0.0,  0, 780),
    ])

    frames, durations = [], []
    for prog, n_chars, cursor_on, mstate, sparkle_big, trash_ang, hd_dy, dur in keyframes:
        fr = base.copy()
        fd = ImageDraw.Draw(fr)

        # Happy Mac + Desktop Icons
        mac_spr = kit.mac_blink if mstate == "blink" else (kit.mac_led_lit if mstate == "led" else kit.mac_open)
        paste_sprite(fr, mac_spr, 194, 156, width=108, shadow=(2, 3, 2, 70))
        paste_sprite(fr, kit.icon_hd, 836, 92 + hd_dy, width=56, shadow=(2, 3, 2, 150))
        draw_icon_label_pill(fd, 836, 130, "Macintosh HD")
        paste_sprite(fr, kit.icon_trash, 836, 338, width=48, angle=trash_ang, shadow=(2, 3, 2, 150))
        draw_icon_label_pill(fd, 836, 381, "Trash")

        # Sparkles
        draw_sparkle(fd, 712, 112, 11 if sparkle_big else 6, color="#111111")
        draw_sparkle(fd, 732, 140, 7 if not sparkle_big else 4, color="#D93030")

        # Tagline
        shown = tagline[:n_chars]
        tx_text = tx + 18
        fd.text((tx_text * SCALE, 189 * SCALE), shown, font=tag_font, fill=hex_rgba("#111111"), anchor="lt")
        if cursor_on:
            cw = fd.textbbox((0, 0), shown, font=tag_font)[2]
            cx0 = tx_text * SCALE + cw + 3 * SCALE
            fd.rectangle((cx0, 189 * SCALE, cx0 + 8 * SCALE, 203 * SCALE), fill=hex_rgba("#111111"))

        # Rolling mechanical slot dials! (Left wheel stops first, crimson right wheel spins longest!)
        for di, (dlabel, dval, is_dark) in enumerate(dial_specs):
            digits = [int(c) for c in f"{max(0, min(999, dval)):03d}"]
            if prog >= 1.0:
                wheel_pos = (float(digits[0]), float(digits[1]), float(digits[2]))
            else:
                wp = []
                for wi, td in enumerate(digits):
                    local_t = min(1.0, max(0.0, (prog - di * 0.06) / (0.52 + wi * 0.16)))
                    eased = ease_out_back(local_t)
                    wp.append(eased * (10.0 * (wi + 1) + td))
                wheel_pos = (wp[0], wp[1], wp[2])
            draw_slot_dial_unit(
                fr, kit,
                dial_start_x + di * (dial_w + dial_gap),
                dial_y, dial_w, dlabel, dval, wheel_pos, dark=is_dark,
            )

        # Blinking live LED indicator on top right of signal label
        led_col = "#D93030" if cursor_on else "#7A2020"
        fd.ellipse((125 * SCALE, 249 * SCALE, 131 * SCALE, 255 * SCALE), fill=hex_rgba(led_col))

        frames.append(fr.convert("RGB").resize((W, H), Image.Resampling.LANCZOS))
        durations.append(dur)

    save_delta_gif(frames, durations, out_path, colors=112)


def build_about_gif(profile: dict, kit: CollageKit, out_path: Path) -> None:
    W, H = 900, 240
    about, pal = profile["about"], profile["palette"]

    base = kit.backdrop(W, H, seed=29)
    paste_sprite(base, kit.torn_red, 22, 134, width=106, angle=-88, shadow=(2, 3, 2, 140))
    paste_sprite(base, kit.torn_lime, 165, 216, width=280, angle=-2.0, shadow=(2, 3, 2, 140))
    paste_sprite(base, kit.torn_red, 706, 214, width=290, angle=2.8, shadow=(2, 3, 2, 140))
    paste_sprite(base, kit.torn_lime, 825, 42, width=140, angle=10, shadow=(2, 3, 2, 120))
    _cb, sb_meta = draw_mac_window(base, kit, (24, 24, 876, 214), about["window_title"], with_scrollbar=True, thumb_frac=0.14, seed=9)
    paste_sprite(base, kit.tape_b, 86, 24, width=108, angle=-4.0, opacity=0.92, shadow=(1, 2, 2, 100))
    paste_sprite(base, kit.tape_a, 826, 212, width=90, angle=4.0, opacity=0.9, shadow=(1, 2, 2, 100))
    paste_sprite(base, kit.pin_d, 858, 48, width=48, angle=16, shadow=(2, 3, 2, 130))

    d = ImageDraw.Draw(base)
    x = 56
    hf = font_display(22)
    headline = about["headline"]
    hl_words = headline.split(" ")
    lead, tail = " ".join(hl_words[:-2]) + " ", " ".join(hl_words[-2:])
    lx = x * SCALE + d.textbbox((0, 0), lead, font=hf)[2]
    tw = d.textbbox((0, 0), tail, font=hf)[2]
    d.polygon([(lx - 2 * SCALE, 85 * SCALE), (lx + tw + 6 * SCALE, 83 * SCALE), (lx + tw + 4 * SCALE, 95 * SCALE), (lx - 4 * SCALE, 96 * SCALE)], fill=hex_rgba(pal["accent_lime"], 220))
    d.text((x * SCALE, 66 * SCALE), headline, font=hf, fill=hex_rgba("#111111"), anchor="lt")
    d.text((x * SCALE, 110 * SCALE), about["line1"], font=font_mono_bold(13.5), fill=hex_rgba("#141414"), anchor="lt")
    yy = 144
    for ln in about["lines"]:
        d.text((x * SCALE, yy * SCALE), ln, font=font_mono(13.5), fill=hex_rgba("#1D1B18"), anchor="lt")
        yy += 24

    # Balanced subtle loop: pulsing star scale, alternating red sparkle, slow scrollbar drift
    states = [
        (18, 6.5, 4.5, 0.10, 750),
        (19.5, 4.0, 7.5, 0.22, 650),
        (18, 7.0, 5.0, 0.34, 750),
        (16.8, 5.0, 6.8, 0.22, 650),
    ]
    frames, durations = [], []
    for star_r, red_r, mini_r, thumb, dur in states:
        fr = base.copy()
        draw_scrollbar_thumb(fr, sb_meta, thumb)
        fd = ImageDraw.Draw(fr)
        draw_star(fd, 796, 114, star_r, filled=False, width=2, color="#111111")
        draw_star(fd, 824, 138, mini_r, filled=True, color="#111111")
        draw_sparkle(fd, 768, 94, red_r, color="#D93030")
        frames.append(fr.convert("RGB").resize((W, H), Image.Resampling.LANCZOS))
        durations.append(dur)

    save_delta_gif(frames, durations, out_path, colors=112)


def build_tools_gif(profile: dict, kit: CollageKit, out_path: Path) -> None:
    W, H = 900, 420
    tools, pal = profile["tools"], profile["palette"]
    cats = tools["categories"]
    total_items = sum(len(c["items"]) for c in cats)

    base = kit.backdrop(W, H, seed=47)
    paste_sprite(base, kit.torn_lime, 190, 22, width=240, angle=-1.8, shadow=(2, 3, 2, 130))
    paste_sprite(base, kit.torn_red, 740, 398, width=220, angle=2.0, shadow=(2, 3, 2, 130))
    title = f"{tools['window_title']}  -  {total_items} items"
    content_box, sb_meta = draw_mac_window(base, kit, (24, 24, 876, 396), title, with_scrollbar=True, thumb_frac=0.18, seed=19)
    paste_sprite(base, kit.tape_a, 96, 22, width=102, angle=-3.0, opacity=0.92, shadow=(1, 2, 2, 100))
    paste_sprite(base, kit.tape_b, 872, 246, width=74, angle=88, opacity=0.88, shadow=(1, 2, 2, 100))
    paste_sprite(base, kit.pin_d, 842, 68, width=52, angle=20, shadow=(2, 3, 2, 125))
    paste_sprite(base, kit.pin_d, 48, 378, width=48, angle=-18, shadow=(2, 3, 2, 125))

    d = ImageDraw.Draw(base)
    cat_font, pill_font = font_mono_bold(13), font_mono_bold(11.5)
    max_pill_x = content_box[2] - 18 * SCALE
    row_top, row_step = 86, 62
    rng = random.Random(2026)

    pills: list[tuple[int, int, int, int, str, bool]] = []
    for ri, cat in enumerate(cats):
        ry = row_top + ri * row_step
        if ri < len(cats) - 1:
            d.line((48 * SCALE, (ry + 40) * SCALE, max_pill_x, (ry + 40) * SCALE), fill=hex_rgba("#BEB5A3", 170), width=SCALE)
        draw_category_icon(d, cat["icon"], 46, ry + 2)
        d.text((88 * SCALE, (ry + 15) * SCALE), cat["label"], font=cat_font, fill=hex_rgba("#111111"), anchor="lm")

        px, pill_h, py0 = 212 * SCALE, 30 * SCALE, ry * SCALE
        for ci, item in enumerate(cat["items"]):
            tw = d.textbbox((0, 0), item, font=pill_font)[2]
            pw = max(46 * SCALE, tw + 22 * SCALE)
            if px + pw > max_pill_x:
                raise RuntimeError(f"Tool pill '{item}' in '{cat['label']}' overflows window bounds!")
            is_dark = ((ri + ci) % 3 == 1) or (ri == 0 and ci == 0)
            if rng.random() < 0.14:
                is_dark = not is_dark
            # Shadow + resting pill
            d.rounded_rectangle((px + 2 * SCALE, py0 + 2 * SCALE, px + pw + 2 * SCALE, py0 + pill_h + 2 * SCALE), radius=8 * SCALE, fill=hex_rgba("#111111"))
            bg_col = "#181818" if is_dark else "#F4EFE4"
            fg_col = "#EFE9DC" if is_dark else "#111111"
            d.rounded_rectangle((px, py0, px + pw, py0 + pill_h), radius=8 * SCALE, fill=hex_rgba(bg_col), outline=hex_rgba("#111111"), width=int(1.8 * SCALE))
            d.text((px + pw // 2, py0 + pill_h // 2 + 1), item, font=pill_font, fill=hex_rgba(fg_col), anchor="mm")
            pills.append((px, py0, px + pw, py0 + pill_h, item, is_dark))
            px += pw + 10 * SCALE

    # Calm signature wave: highlight one pill at a time in acid lime (#E5F344) + subtle scrollbar drift
    frames, durations = [], []
    n_pills = len(pills)
    for idx, (x0, y0, x1, y1, label, _is_dark) in enumerate(pills):
        fr = base.copy()
        thumb = 0.10 + 0.72 * (0.5 - 0.5 * math.cos(2 * math.pi * idx / max(1, n_pills)))
        draw_scrollbar_thumb(fr, sb_meta, thumb)
        fd = ImageDraw.Draw(fr)
        fd.rounded_rectangle((x0, y0, x1, y1), radius=8 * SCALE, fill=hex_rgba(pal["accent_lime"]), outline=hex_rgba("#111111"), width=int(2.2 * SCALE))
        fd.text(((x0 + x1) // 2, (y0 + y1) // 2 + 1), label, font=pill_font, fill=hex_rgba("#111111"), anchor="mm")
        frames.append(fr.convert("RGB").resize((W, H), Image.Resampling.LANCZOS))
        durations.append(360)

    save_delta_gif(frames, durations, out_path, colors=112)


def build_upto_gif(profile: dict, kit: CollageKit, out_path: Path) -> None:
    W, H = 900, 258
    upto = profile["upto"]

    base = kit.backdrop(W, H, seed=73)
    paste_sprite(base, kit.torn_red, 140, 232, width=250, angle=2.2, shadow=(2, 3, 2, 130))
    paste_sprite(base, kit.torn_lime, 760, 28, width=210, angle=-2.6, shadow=(2, 3, 2, 130))
    _cb, sb_meta = draw_mac_window(base, kit, (24, 24, 876, 232), upto["window_title"], with_scrollbar=True, thumb_frac=0.58, seed=31)
    paste_sprite(base, kit.tape_a, 78, 22, width=96, angle=-5, opacity=0.9, shadow=(1, 2, 2, 100))
    paste_sprite(base, kit.tape_b, 818, 228, width=92, angle=4, opacity=0.9, shadow=(1, 2, 2, 100))
    paste_sprite(base, kit.pin_d, 850, 56, width=48, angle=28, shadow=(2, 3, 2, 125))

    d = ImageDraw.Draw(base)
    bf = font_mono(13.5)
    bx, by = 212, 76
    bullet_markers = []
    for bi, lines in enumerate(upto["bullets"]):
        bullet_markers.append((bx, by + 9, bi))
        for li, line in enumerate(lines):
            d.text(((bx + 18) * SCALE, (by + li * 21) * SCALE), line, font=bf, fill=hex_rgba("#141414"), anchor="lt")
        by += len(lines) * 21 + 14

    # Calm mascot bobbing + alternating sparkles + gentle scrollbar drift
    states = [
        (0,   7.5, 5.0, 0.50, 520),
        (-3,  4.8, 8.2, 0.56, 480),
        (-5,  7.5, 5.0, 0.62, 520),
        (-3,  4.8, 8.2, 0.56, 480),
    ]
    frames, durations = [], []
    for si, (dy, r_red, r_blk, thumb, dur) in enumerate(states):
        fr = base.copy()
        draw_scrollbar_thumb(fr, sb_meta, thumb)
        paste_sprite(fr, kit.mascot, 118, 140 + dy, width=116, shadow=(2, 3, 2, 65))
        fd = ImageDraw.Draw(fr)
        draw_sparkle(fd, 56, 78, r_red, color="#D93030")
        draw_sparkle(fd, 180, 196, r_blk, color="#111111")
        for mx, my, bi in bullet_markers:
            col = "#D93030" if (bi + si) % 3 == 1 else "#111111"
            draw_sparkle(fd, mx, my, 6.5, color=col)
        frames.append(fr.convert("RGB").resize((W, H), Image.Resampling.LANCZOS))
        durations.append(dur)

    save_delta_gif(frames, durations, out_path, colors=112)


# ---------------------------------------------------------------------------
# Pure SMIL-Animated SVG Builders (GitHub camo-safe, strict XML escaping)
# ---------------------------------------------------------------------------

def esc(text: str) -> str:
    return html.escape(str(text), quote=True)


def build_launch_os_svg(profile: dict, out_path: Path) -> None:
    pal = profile["palette"]
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="900" height="76" viewBox="0 0 900 76" font-family="'Cascadia Mono', Consolas, 'Courier New', monospace">
  <defs>
    <pattern id="os-dot" width="6" height="6" patternUnits="userSpaceOnUse">
      <rect width="6" height="6" fill="#141414"/>
      <rect width="1" height="1" fill="#2E2C28"/>
    </pattern>
  </defs>
  <rect width="900" height="76" fill="url(#os-dot)"/>
  <!-- Torn lime edge accent behind button -->
  <polygon points="18,52 96,49 180,54 270,50 310,68 210,65 112,70 18,66" fill="{pal['accent_lime']}"/>
  <polygon points="620,6 710,4 800,8 882,5 884,22 790,18 696,23 620,19" fill="{pal['accent_red']}"/>
  <!-- Hard shadow + cream interactive System 6 banner -->
  <rect x="29" y="16" width="852" height="48" fill="#090909"/>
  <rect x="24" y="11" width="852" height="48" fill="#EFE9DC" stroke="#111111" stroke-width="2.4">
    <animate attributeName="stroke" values="#111111;#D93030;#111111" dur="3.6s" repeatCount="indefinite"/>
  </rect>
  <!-- Mini blinking Mac icon badge -->
  <rect x="42" y="19" width="28" height="32" rx="3" fill="#F4EFE4" stroke="#111111" stroke-width="2"/>
  <rect x="46" y="23" width="20" height="16" fill="#EFE9DC" stroke="#111111" stroke-width="1.6"/>
  <rect x="51" y="27" width="2.5" height="4.5" fill="#111111">
    <animate attributeName="height" values="4.5;4.5;0.9;4.5" keyTimes="0;0.9;0.94;1" dur="4s" repeatCount="indefinite"/>
  </rect>
  <rect x="58.5" y="27" width="2.5" height="4.5" fill="#111111">
    <animate attributeName="height" values="4.5;4.5;0.9;4.5" keyTimes="0;0.9;0.94;1" dur="4s" repeatCount="indefinite"/>
  </rect>
  <path d="M50 35 Q56 39 62 35" fill="none" stroke="#111111" stroke-width="1.5"/>
  <rect x="48" y="44" width="10" height="2" fill="#111111"/>
  <circle cx="62" cy="45" r="1.4" fill="#D93030">
    <animate attributeName="opacity" values="1;0.2;1" dur="1.6s" repeatCount="indefinite"/>
  </circle>
  <!-- Copy -->
  <text x="86" y="33" font-size="15.5" font-weight="700" fill="#111111">INTERACTIVE SYSTEM 6 DESKTOP</text>
  <text x="86" y="49" font-size="10.8" fill="#4A463E">drag windows  &#x2022;  filter tools  &#x2022;  play Snake.exe on live GitHub graph</text>
  <!-- CTA button with pulsing lime border + gentle arrow nudge -->
  <rect x="650" y="18" width="212" height="34" rx="6" fill="none" stroke="{pal['accent_lime']}" stroke-width="3">
    <animate attributeName="stroke-width" values="3;1;3" dur="2.1s" repeatCount="indefinite"/>
  </rect>
  <rect x="654" y="21" width="204" height="28" rx="5" fill="#111111"/>
  <text x="744" y="39" font-size="12" font-weight="700" text-anchor="middle" fill="{pal['accent_lime']}">BOOT OS</text>
  <text x="794" y="39" font-size="13" font-weight="700" text-anchor="middle" fill="#EFE9DC">&#x2197;
    <animateTransform attributeName="transform" type="translate" values="0,0;3,-2;0,0" dur="1.8s" repeatCount="indefinite"/>
  </text>
  <rect x="814" y="28" width="7" height="13" fill="{pal['accent_lime']}">
    <animate attributeName="opacity" values="1;0;1" dur="1.0s" repeatCount="indefinite" calcMode="discrete"/>
  </rect>
</svg>'''
    out_path.write_text(svg, encoding="utf-8")


def build_ticker_svg(text: str, accent_hex: str, out_path: Path) -> None:
    chunk = f"{text}   ✦   "
    full = esc(chunk * 3)
    travel = max(480, int(len(chunk) * 8.1))
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="900" height="44" viewBox="0 0 900 44" font-family="'Cascadia Mono', Consolas, 'Courier New', monospace">
  <defs>
    <clipPath id="tk-clip"><rect x="0" y="6" width="900" height="32"/></clipPath>
  </defs>
  <rect width="900" height="44" fill="#141414"/>
  <rect x="0" y="5" width="900" height="34" fill="#0B0B0B"/>
  <polygon points="0,5 900,5 900,8 860,6 790,9 680,6 540,9 410,6 250,9 120,6 0,8" fill="{accent_hex}">
    <animate attributeName="opacity" values="1;0.7;1" dur="3.4s" repeatCount="indefinite"/>
  </polygon>
  <polygon points="0,39 900,39 900,36 820,38 710,35 580,38 430,35 280,38 140,35 0,37" fill="{accent_hex}">
    <animate attributeName="opacity" values="0.7;1;0.7" dur="3.4s" repeatCount="indefinite"/>
  </polygon>
  <g clip-path="url(#tk-clip)">
    <text x="0" y="27" font-size="13" font-weight="700" letter-spacing="1.4" fill="#EFE9DC">{full}
      <animateTransform attributeName="transform" type="translate" from="0 0" to="-{travel} 0" dur="22s" repeatCount="indefinite"/>
    </text>
  </g>
</svg>'''
    out_path.write_text(svg, encoding="utf-8")


def wrap_line(text: str, max_chars: int = 44, max_lines: int = 2) -> list[str]:
    words, lines, cur = text.split(), [], ""
    for w in words:
        cand = f"{cur} {w}".strip()
        if len(cand) <= max_chars:
            cur = cand
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines[:max_lines]


def build_project_card_svg(project: dict, pal: dict, idx: int, out_path: Path) -> None:
    accent = pal["accent_lime"] if project.get("accent") == "lime" else pal["accent_red"]
    accent_fg = "#111111" if project.get("accent") == "lime" else "#EFE9DC"
    title = esc(project["title"])
    lang = esc(project["lang"])
    badge = esc(project["badge"])
    stars = int(project.get("stars", 0))
    lines = wrap_line(project["desc"], max_chars=44, max_lines=2)
    line1 = esc(lines[0]) if lines else ""
    line2 = esc(lines[1]) if len(lines) > 1 else ""
    delay = f"{(idx * 0.37) % 2.0:.2f}s"

    # Estimate cursor X right after repo name (18px monospace ≈ 10.2px/char)
    cur_x = min(392, 98 + len(project["repo"]) * 10.6 + 5)
    star_fg = "#E5F344" if project.get("accent") == "lime" else "#FF8585"
    star_svg = ""
    if stars > 0:
        star_svg = f'''
  <rect x="126" y="132" width="48" height="22" rx="5" fill="#181818" stroke="#111111" stroke-width="1.5"/>
  <text x="150" y="147" font-size="11" font-weight="700" text-anchor="middle" fill="{star_fg}">&#x2605; {stars}
    <animate attributeName="opacity" values="1;0.65;1" dur="2.6s" begin="{delay}" repeatCount="indefinite"/>
  </text>'''

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="440" height="176" viewBox="0 0 440 176" font-family="'Cascadia Mono', Consolas, 'Courier New', monospace">
  <defs>
    <pattern id="pdot-{esc(project['slug'])}" width="6" height="6" patternUnits="userSpaceOnUse">
      <rect width="6" height="6" fill="#141414"/>
      <rect width="1" height="1" fill="#2E2C28"/>
    </pattern>
    <pattern id="pstr-{esc(project['slug'])}" width="4" height="3" patternUnits="userSpaceOnUse">
      <rect width="4" height="3" fill="#EFE9DC"/>
      <rect width="4" height="1" fill="#1A1A1A"/>
    </pattern>
  </defs>
  <rect width="440" height="176" fill="url(#pdot-{esc(project['slug'])})"/>
  <polygon points="8,154 20,148 38,153 66,149 98,154 140,148 190,152 190,170 156,166 112,171 64,167 16,170" fill="{accent}"/>
  <rect x="16" y="16" width="414" height="148" fill="#090909"/>
  <rect x="11" y="11" width="414" height="148" fill="#EFE9DC" stroke="#111111" stroke-width="2.2"/>
  <rect x="13" y="13" width="410" height="20" fill="url(#pstr-{esc(project['slug'])})"/>
  <line x1="11" y1="33" x2="425" y2="33" stroke="#111111" stroke-width="2"/>
  <rect x="136" y="13" width="164" height="20" fill="#EFE9DC"/>
  <text x="218" y="27" font-size="11.5" font-weight="700" text-anchor="middle" fill="#111111">{title}</text>
  <rect x="19" y="17" width="11" height="11" fill="#EFE9DC" stroke="#111111" stroke-width="1.8"/>
  <rect x="406" y="17" width="11" height="11" fill="#EFE9DC" stroke="#111111" stroke-width="1.8"/>
  <polygon points="374,2 426,12 422,26 370,15" fill="#D7CCB4" opacity="0.88">
    <animate attributeName="opacity" values="0.88;0.74;0.88" dur="4.2s" begin="{delay}" repeatCount="indefinite"/>
  </polygon>
  <rect x="28" y="48" width="58" height="19" rx="3" fill="{accent}" stroke="#111111" stroke-width="1.5"/>
  <circle cx="38" cy="57.5" r="3" fill="{accent_fg}">
    <animate attributeName="opacity" values="1;0.25;1" dur="1.8s" begin="{delay}" repeatCount="indefinite"/>
  </circle>
  <text x="61" y="61" font-size="10" font-weight="700" text-anchor="middle" fill="{accent_fg}">{badge}</text>
  <text x="98" y="63" font-size="18" font-weight="700" fill="#111111">{esc(project['repo'])}</text>
  <rect x="{cur_x:.1f}" y="61" width="9" height="2.4" fill="{accent if project.get('accent') == 'red' else '#111111'}">
    <animate attributeName="opacity" values="1;0;1" dur="1.15s" begin="{delay}" repeatCount="indefinite" calcMode="discrete"/>
  </rect>
  <line x1="28" y1="76" x2="406" y2="76" stroke="#222222" stroke-width="1.2" stroke-dasharray="3 3"/>
  <text x="28" y="98" font-size="12" fill="#2A2722">{line1}</text>
  <text x="28" y="116" font-size="12" fill="#2A2722">{line2}</text>
  <rect x="28" y="132" width="90" height="22" rx="5" fill="#F4EFE4" stroke="#111111" stroke-width="1.6"/>
  <text x="73" y="147" font-size="11" font-weight="700" text-anchor="middle" fill="#111111">{lang}</text>{star_svg}
  <rect x="330" y="132" width="76" height="22" rx="5" fill="#111111"/>
  <text x="360" y="147" font-size="11" font-weight="700" text-anchor="middle" fill="#EFE9DC">OPEN</text>
  <text x="392" y="147" font-size="11" font-weight="700" text-anchor="middle" fill="{accent}">&#x2197;
    <animateTransform attributeName="transform" type="translate" values="0,0;2,-1.5;0,0" dur="2.2s" begin="{delay}" repeatCount="indefinite"/>
  </text>
</svg>'''
    out_path.write_text(svg, encoding="utf-8")


def connect_icon_svg(icon: str) -> str:
    if icon == "linkedin":
        return '''
  <rect x="38" y="54" width="64" height="64" rx="10" fill="#181818" stroke="#111111" stroke-width="2.5"/>
  <text x="70" y="99" font-size="34" font-weight="700" text-anchor="middle" fill="#EFE9DC">in</text>'''
    if icon == "github":
        return '''
  <rect x="38" y="54" width="64" height="64" rx="10" fill="#181818" stroke="#111111" stroke-width="2.5"/>
  <path d="M70 67 C56 67 47 76 47 89 C47 99 53 108 62 111 C63 111 64 110 64 109 L64 104 C58 105 56 101 56 101 C55 98 53 97 53 97 C51 96 53 96 53 96 C55 96 57 98 57 98 C59 102 62 101 64 100 C64 98 65 97 66 96 C61 95 55 93 55 85 C55 82 56 80 58 78 C58 77 57 74 58 71 C58 71 60 70 65 73 C67 72 68 72 70 72 C72 72 73 72 75 73 C80 70 82 71 82 71 C83 74 82 77 82 78 C84 80 85 82 85 85 C85 93 79 95 74 96 C75 97 76 99 76 101 L76 109 C76 110 77 111 78 111 C87 108 93 99 93 89 C93 76 84 67 70 67 Z" fill="#EFE9DC"/>'''
    if icon == "x":
        return '''
  <rect x="38" y="54" width="64" height="64" rx="10" fill="#181818" stroke="#111111" stroke-width="2.5"/>
  <path d="M54 68 L63 68 L71 80 L81 68 L87 68 L74 84 L89 104 L80 104 L70 90 L59 104 L53 104 L67 87 Z" fill="#EFE9DC"/>'''
    return '''
  <circle cx="70" cy="86" r="30" fill="#F4EFE4" stroke="#111111" stroke-width="3.2"/>
  <ellipse cx="70" cy="86" rx="13" ry="30" fill="none" stroke="#111111" stroke-width="2.4">
    <animate attributeName="rx" values="13;4;13" dur="3.4s" repeatCount="indefinite"/>
  </ellipse>
  <line x1="40" y1="86" x2="100" y2="86" stroke="#111111" stroke-width="2.4"/>
  <line x1="46" y1="71" x2="94" y2="71" stroke="#111111" stroke-width="1.8"/>
  <line x1="46" y1="101" x2="94" y2="101" stroke="#111111" stroke-width="1.8"/>'''


def build_connect_card_svg(card: dict, pal: dict, idx: int, out_path: Path) -> None:
    accent = pal["accent_lime"] if card.get("accent") == "lime" else pal["accent_red"]
    btn_fg = "#111111" if card.get("accent") == "lime" else "#EFE9DC"
    slug = esc(card["slug"])
    delay = f"{idx * 0.48:.2f}s"
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="440" height="156" viewBox="0 0 440 156" font-family="'Cascadia Mono', Consolas, 'Courier New', monospace">
  <defs>
    <pattern id="cdot-{slug}" width="6" height="6" patternUnits="userSpaceOnUse">
      <rect width="6" height="6" fill="#141414"/>
      <rect width="1" height="1" fill="#2E2C28"/>
    </pattern>
    <pattern id="cstr-{slug}" width="4" height="3" patternUnits="userSpaceOnUse">
      <rect width="4" height="3" fill="#EFE9DC"/>
      <rect width="4" height="1" fill="#1A1A1A"/>
    </pattern>
  </defs>
  <rect width="440" height="156" fill="url(#cdot-{slug})"/>
  <polygon points="290,136 330,132 375,137 424,132 432,148 390,152 340,147 290,151" fill="{accent}"/>
  <rect x="16" y="16" width="414" height="128" fill="#090909"/>
  <rect x="11" y="11" width="414" height="128" fill="#EFE9DC" stroke="#111111" stroke-width="2.2"/>
  <rect x="13" y="13" width="410" height="20" fill="url(#cstr-{slug})"/>
  <line x1="11" y1="33" x2="425" y2="33" stroke="#111111" stroke-width="2"/>
  <rect x="120" y="13" width="196" height="20" fill="#EFE9DC"/>
  <text x="218" y="27" font-size="11.5" font-weight="700" text-anchor="middle" fill="#111111">{esc(card['window_title'])}</text>
  <rect x="19" y="17" width="11" height="11" fill="#EFE9DC" stroke="#111111" stroke-width="1.8"/>
  <circle cx="24.5" cy="22.5" r="2" fill="{accent}">
    <animate attributeName="opacity" values="0;1;0" dur="3.0s" begin="{delay}" repeatCount="indefinite"/>
  </circle>
  <rect x="406" y="17" width="11" height="11" fill="#EFE9DC" stroke="#111111" stroke-width="1.8"/>
  <polygon points="18,4 74,10 72,22 14,16" fill="#D7CCB4" opacity="0.88"/>
  <g>
    <animateTransform attributeName="transform" type="translate" values="0,0;0,-4;0,0" dur="2.8s" begin="{delay}" repeatCount="indefinite"/>{connect_icon_svg(card['icon'])}
  </g>
  <text x="124" y="70" font-size="22" font-weight="700" fill="#111111">{esc(card['label'])}</text>
  <text x="124" y="92" font-size="12.5" fill="#4A463E">{esc(card['subtitle'])}</text>
  <rect x="122" y="102" width="112" height="28" rx="7" fill="none" stroke="#111111" stroke-width="2.5">
    <animate attributeName="stroke-width" values="2.5;1;2.5" dur="2.0s" begin="{delay}" repeatCount="indefinite"/>
  </rect>
  <rect x="126" y="105" width="104" height="22" rx="5" fill="{accent}" stroke="#111111" stroke-width="1.6"/>
  <text x="168" y="120" font-size="11.5" font-weight="700" text-anchor="middle" fill="{btn_fg}">{esc(card['cta'])}</text>
  <text x="205" y="120" font-size="11.5" font-weight="700" text-anchor="middle" fill="{btn_fg}">&#x2197;
    <animateTransform attributeName="transform" type="translate" values="0,0;2,-1.5;0,0" dur="2.2s" begin="{delay}" repeatCount="indefinite"/>
  </text>
</svg>'''
    out_path.write_text(svg, encoding="utf-8")


def build_footer_stamp_svg(stats: dict, handle: str, out_path: Path) -> None:
    contribs = stats.get("contribs", 0)
    line = f"{stats['repos']} REPOS  //  {contribs} CONTRIBS  //  {stats['prs']} PRS  //  {stats['issues']} ISSUES  //  {stats['as_of']}"
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="900" height="52" viewBox="0 0 900 52" font-family="'Cascadia Mono', Consolas, 'Courier New', monospace">
  <rect width="900" height="52" fill="#141414"/>
  <rect x="16" y="8" width="868" height="36" fill="#0B0B0B" stroke="#E5F344" stroke-width="1.6"/>
  <rect x="16" y="8" width="10" height="36" fill="#D93030">
    <animate attributeName="opacity" values="1;0.55;1" dur="2.8s" repeatCount="indefinite"/>
  </rect>
  <text x="40" y="31" font-size="12" font-weight="700" fill="#EFE9DC" letter-spacing="0.8">{esc(line)}</text>
  <text x="844" y="31" font-size="12" font-weight="700" text-anchor="end" fill="#E5F344">EOF // @{esc(handle.upper())}</text>
  <rect x="854" y="19" width="10" height="14" fill="#E5F344">
    <animate attributeName="opacity" values="1;0;1" dur="1.1s" repeatCount="indefinite" calcMode="discrete"/>
  </rect>
</svg>'''
    out_path.write_text(svg, encoding="utf-8")


# ---------------------------------------------------------------------------
# Export Clean Sprites & Data for GitHub Pages Interactive Web OS (`docs/`)
# ---------------------------------------------------------------------------

def export_docs_bundle(kit: CollageKit) -> None:
    DOCS_MEDIA.mkdir(parents=True, exist_ok=True)
    DOCS_DATA.mkdir(parents=True, exist_ok=True)

    # Compact transparent sprites for Web OS
    sprites = {
        "mac_open.png": (kit.mac_open, 340),
        "mac_blink.png": (kit.mac_blink, 340),
        "mac_led.png": (kit.mac_led_lit, 340),
        "icon_hd.png": (kit.icon_hd, 140),
        "icon_folder.png": (kit.icon_folder, 140),
        "icon_trash.png": (kit.icon_trash, 140),
        "mascot.png": (kit.mascot, 260),
        "tape_a.png": (kit.tape_a, 240),
        "tape_b.png": (kit.tape_b, 240),
        "pin_d.png": (kit.pin_d, 140),
        "torn_lime.png": (kit.torn_lime, 460),
        "torn_red.png": (kit.torn_red, 460),
    }
    if kit.slot_bezel is not None:
        sprites["slot_dial_bezel.png"] = (kit.slot_bezel, 380)
    for fname, (img, max_w) in sprites.items():
        if img.width > max_w:
            nh = max(1, int(img.height * (max_w / img.width)))
            img = img.resize((max_w, nh), Image.Resampling.LANCZOS)
        img.save(DOCS_MEDIA / fname, format="PNG", optimize=True)

    # Copy backdrop & paper textures
    kit.bg_dark.resize((1280, int(kit.bg_dark.height * 1280 / kit.bg_dark.width)), Image.Resampling.LANCZOS).save(DOCS_MEDIA / "bg_photocopy.jpg", quality=82, optimize=True)
    kit.paper_cream.resize((1024, int(kit.paper_cream.height * 1024 / kit.paper_cream.width)), Image.Resampling.LANCZOS).save(DOCS_MEDIA / "paper_cream.jpg", quality=82, optimize=True)

    # Sync JSON data
    shutil.copyfile(PROFILE_PATH, DOCS_DATA / "profile.json")
    if STATS_PATH.exists():
        shutil.copyfile(STATS_PATH, DOCS_DATA / "stats.json")
    if CONTRIB_PATH.exists():
        shutil.copyfile(CONTRIB_PATH, DOCS_DATA / "contributions.json")


# ---------------------------------------------------------------------------
# README Generator (with GitHub-Native Interactive <details> Drawers)
# ---------------------------------------------------------------------------

def build_readme_md(profile: dict, out_path: Path) -> None:
    ident = profile["identity"]
    projs = profile["projects"]["items"]
    cards = profile["connect"]["cards"]
    os_url = profile.get("os_url", "https://ur-sriram.github.io/ur-sriram/")

    def pair_rows(items: list[dict], fn) -> str:
        lines = []
        for i in range(0, len(items), 2):
            row = [fn(items[i])]
            if i + 1 < len(items):
                row.append(fn(items[i + 1]))
            lines.append("  " + "\n  ".join(row))
        return "\n  <br>\n".join(lines)

    proj_html = pair_rows(
        projs,
        lambda p: f'<a href="{esc(p["url"])}"><img src="assets/proj-{esc(p["slug"])}.svg" alt="{esc(p["repo"])}: {esc(p["desc"])}" width="48%"></a>',
    )
    conn_html = pair_rows(
        cards,
        lambda c: f'<a href="{esc(c["url"])}"><img src="assets/connect-{esc(c["slug"])}.svg" alt="{esc(c["label"])} — {esc(c["subtitle"])}" width="48%"></a>',
    )

    # Real archive rows for collapsible <details> drawer
    archive_rows = []
    for repo in profile.get("archive", []):
        star_txt = f"★ {repo['stars']}" if repo.get("stars", 0) > 0 else "—"
        live = f" · [Live ↗]({repo['homepage']})" if repo.get("homepage") else ""
        archive_rows.append(f"| [`{repo['name']}`]({repo['url']}){live} | `{repo['lang']}` | {star_txt} |")
    archive_table = "\n".join(archive_rows)

    md = f'''<!--
  Editorial Punk / Macintosh System 6 Profile README for @{ident["github_id"]}.
  - Edit copy, links, stack, or projects in profile.json and run: python scripts/build_readme.py
  - assets/snake.svg + assets/contributions.json auto-update daily via .github/workflows/snake.yml
  - Interactive playable Web OS lives in docs/ -> {os_url}
-->
<p align="center">
  <img src="assets/header.gif" alt="{esc(ident['greeting'])} — {esc(ident['role'])}" width="100%">
  <img src="assets/about.gif" alt="About {esc(ident['github_id'])}" width="100%">
  <img src="assets/tools.gif" alt="Tools and tech stack" width="100%">
  <a href="{esc(os_url)}"><img src="assets/launch-os.svg" alt="Boot Interactive System 6 OS" width="100%"></a>
  <img src="assets/ticker-builds.svg" alt="Selected Builds" width="100%">
</p>

<p align="center">
{proj_html}
</p>

<p align="center">
  <img src="assets/upto.gif" alt="What I'm up to" width="100%">
  <img src="assets/ticker-connect.svg" alt="Connect" width="100%">
</p>

<p align="center">
{conn_html}
</p>

<details>
<summary><b>[DIR] Browse Repository Archive ({len(profile.get('archive', []))} original repos + 2 forks)</b></summary>

<br>

| Repository | Primary | Stars |
| :--- | :---: | :---: |
{archive_table}

</details>

<details>
<summary><b>[SYS] Interactive OS, Auto-Update Schedule &amp; Credits</b></summary>

- **Playable Web OS:** [{os_url}]({os_url}) — rolling odometer dials, draggable System 6 windows, Windowshade & Dock, `Terminal.exe`, `Ctrl+K` Launcher, `Finder.app`, `Notes.txt`, `Paint.exe`, and playable `Snake.exe`.
- **100% Auto-Updating Stats & Snake:** `.github/workflows/auto-update.yml` runs nightly at `02:17 UTC` (plus manual dispatch) to refresh **Stars, Contribs, Repos, Followers, PRs, Issues, hero slot dials, project star badges, archive table, and `snake.svg`**.
- **Customize Later:** Edit `_edit_me` fields in `profile.json`, run `python scripts/build_readme.py`, and push. Agent instructions live in [`AGENTS.md`](AGENTS.md).
- **Layout Inspiration:** Classic Macintosh System 6 concept inspired by [`manasvinaik/manasvinaik`](https://github.com/manasvinaik/manasvinaik), rebuilt in a hybrid editorial-punk collage style.

</details>

<p align="center">
  <img src="assets/snake.svg" alt="Contribution Snake — live GitHub calendar" width="100%">
  <img src="assets/footer-stamp.svg" alt="End of file — {esc(ident['github_id'])}" width="100%">
</p>
'''
    out_path.write_text(md, encoding="utf-8")


# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------

def main() -> None:
    ap = argparse.ArgumentParser(description="Build editorial-punk System 6 README + Web OS assets.")
    ap.add_argument("--ci-stats", action="store_true", help="Fast CI refresh: rebuild header dials, proj stars, footer, docs/data, and README.")
    args = ap.parse_args()

    profile = json.loads(PROFILE_PATH.read_text(encoding="utf-8"))
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    pal = profile["palette"]

    print("Loading Nano Banana collage kit...")
    kit = CollageKit(RAW_DIR)

    print("Rendering hero header.gif with rolling slot dials...")
    build_header_gif(profile, kit, ASSETS_DIR / "header.gif")

    if not args.ci_stats:
        print("Rendering about.gif, tools.gif, upto.gif...")
        build_about_gif(profile, kit, ASSETS_DIR / "about.gif")
        build_tools_gif(profile, kit, ASSETS_DIR / "tools.gif")
        build_upto_gif(profile, kit, ASSETS_DIR / "upto.gif")

    for old in ("about.png", "tools.png", "upto.png"):
        p = ASSETS_DIR / old
        if p.exists():
            p.unlink()

    print("Rendering animated SVGs...")
    if not args.ci_stats:
        build_launch_os_svg(profile, ASSETS_DIR / "launch-os.svg")
        build_ticker_svg(profile["projects"]["ticker"], pal["accent_lime"], ASSETS_DIR / "ticker-builds.svg")
        build_ticker_svg(profile["connect"]["ticker"], pal["accent_red"], ASSETS_DIR / "ticker-connect.svg")
        for idx, card in enumerate(profile["connect"]["cards"]):
            build_connect_card_svg(card, pal, idx, ASSETS_DIR / f"connect-{card['slug']}.svg")
    for idx, proj in enumerate(profile["projects"]["items"]):
        build_project_card_svg(proj, pal, idx, ASSETS_DIR / f"proj-{proj['slug']}.svg")
    build_footer_stamp_svg(profile["stats"], profile["identity"]["github_id"], ASSETS_DIR / "footer-stamp.svg")

    if not args.ci_stats:
        print("Exporting Web OS sprites & data to docs/...")
        export_docs_bundle(kit)
    else:
        DOCS_DATA.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(PROFILE_PATH, DOCS_DATA / "profile.json")
        if STATS_PATH.exists():
            shutil.copyfile(STATS_PATH, DOCS_DATA / "stats.json")
        if CONTRIB_PATH.exists():
            shutil.copyfile(CONTRIB_PATH, DOCS_DATA / "contributions.json")

    print("Writing README.md...")
    build_readme_md(profile, ROOT / "README.md")

    total_kb = sum(p.stat().st_size for p in ASSETS_DIR.iterdir() if p.is_file() and p.suffix in (".gif", ".png", ".svg")) / 1024
    print(f"Done! Rendered assets total: {total_kb:.1f} KB")
    for fn in ("header.gif", "about.gif", "tools.gif", "upto.gif", "snake.svg", "launch-os.svg"):
        fp = ASSETS_DIR / fn
        if fp.exists():
            print(f"  {fn:18s} {fp.stat().st_size / 1024:6.1f} KB")


if __name__ == "__main__":
    main()
