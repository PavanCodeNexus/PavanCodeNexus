"""Generate a clean, low-grain cobalt-blue & deep-navy halftone dot portrait
on a light cream background from assets/source/photo.{jpg,jpeg,png,webp},
saved as base64 in data/portrait_b64.txt.

Tuned for:
- Lighter, airy background (soft radial studio fade so dark wall doesn't dominate)
- Strong face contrast (S-curve + unsharp mask)
- Less grain (cleaner 48x48 halftone grid with smooth anti-aliased dots)
"""
from __future__ import annotations

import base64
import io
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps

ROOT = Path(__file__).resolve().parent.parent
SOURCE_DIR = ROOT / "assets" / "source"
OUT_B64 = ROOT / "data" / "portrait_b64.txt"
OUT_PREVIEW = SOURCE_DIR / "portrait_final_crop.png"

SIZE = 440      # anti-aliased supersampling canvas
RENDER_SS = 2   # 2x supersample for ultra-smooth, grain-free dot edges
DOT_GRID = 54   # clean, crisp halftone — sharp facial detail, zero moire/grain
BG_CREAM = (247, 245, 239)


def find_photo() -> Path | None:
    for ext in (".jpg", ".jpeg", ".png", ".webp"):
        candidate = SOURCE_DIR / f"photo{ext}"
        if candidate.exists():
            return candidate
    if SOURCE_DIR.exists():
        for p in sorted(SOURCE_DIR.iterdir()):
            if (
                p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp")
                and not p.name.startswith(("debug_", "preview_", "final_", "compare_", "portrait_final_crop"))
            ):
                return p
    return None


def apply_light_studio_fade(gray_arr: np.ndarray) -> np.ndarray:
    """Gently lift the outer studio wall toward bright cream without cutting hair."""
    h, w = gray_arr.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    # Elliptical studio spotlight centered slightly low to keep full head & shoulders
    nx = (xx / w - 0.50) / 0.39
    ny = (yy / h - 0.56) / 0.46
    d = np.sqrt(nx * nx + ny * ny)
    # Smoothly fade outer wall (d > 0.62) up to near-white by d = 1.06
    fade = np.clip((d - 0.62) / (1.06 - 0.62), 0.0, 1.0)
    fade = fade * fade * (3.0 - 2.0 * fade)  # smoothstep
    # Lift outer wall cleanly toward cream
    return gray_arr * (1.0 - 0.92 * fade) + 1.0 * (0.92 * fade)


def render_clean_halftone(rgb_img: Image.Image) -> Image.Image:
    cropped = ImageOps.fit(rgb_img, (SIZE, SIZE), method=Image.LANCZOS, centering=(0.52, 0.36))
    gray = cropped.convert("L")
    gray = ImageEnhance.Brightness(gray).enhance(1.12)
    gray = ImageEnhance.Contrast(gray).enhance(1.32)
    gray = gray.filter(ImageFilter.GaussianBlur(radius=0.8))  # reduce sensor grain
    gray = gray.filter(ImageFilter.UnsharpMask(radius=2.2, percent=145, threshold=4))

    small = gray.resize((DOT_GRID, DOT_GRID), Image.LANCZOS)
    arr = np.asarray(small, dtype=np.float32) / 255.0

    # Gentle S-curve for stronger face contrast
    arr = np.clip((arr - 0.5) * 1.28 + 0.52, 0.0, 1.0)
    arr = apply_light_studio_fade(arr)

    darkness = np.power(np.clip(1.0 - arr, 0.0, 1.0), 1.10)

    hi_size = SIZE * RENDER_SS
    canvas = Image.new("RGB", (hi_size, hi_size), BG_CREAM)
    draw = ImageDraw.Draw(canvas)
    step = hi_size / DOT_GRID
    max_r = step * 0.47

    for row in range(DOT_GRID):
        for col in range(DOT_GRID):
            val = float(darkness[row, col])
            if val < 0.04:
                continue
            r = max_r * float(np.sqrt(val))
            cx = (col + 0.5) * step
            cy = (row + 0.5) * step
            # Soft periwinkle (light midtones) -> royal blue -> deep navy (hair/eyes)
            if val < 0.45:
                t = val / 0.45
                cr = int(143 * (1.0 - t) + 11 * t)
                cg = int(163 * (1.0 - t) + 61 * t)
                cb = int(255 * (1.0 - t) + 255 * t)
            else:
                t = min(1.0, (val - 0.45) / 0.55)
                cr = int(11 * (1.0 - t) + 10 * t)
                cg = int(61 * (1.0 - t) + 22 * t)
                cb = int(255 * (1.0 - t) + 64 * t)
            draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(cr, cg, cb))

    return canvas.resize((SIZE, SIZE), Image.LANCZOS)


def main() -> int:
    photo = find_photo()
    if photo is None:
        print(f"No photo in {SOURCE_DIR}. Keeping existing {OUT_B64.name} if present.")
        return 0

    rgb = Image.open(photo).convert("RGB")
    art = render_clean_halftone(rgb)
    art.save(OUT_PREVIEW, format="PNG", optimize=True)

    # Compact 32-color indexed PNG for razor-smooth, low-grain dots under 200 KB total SVG
    art_q = art.quantize(colors=32, method=Image.Quantize.MEDIANCUT)
    buf = io.BytesIO()
    art_q.save(buf, format="PNG", optimize=True)
    raw = buf.getvalue()
    b64 = base64.b64encode(raw).decode("ascii")

    OUT_B64.parent.mkdir(parents=True, exist_ok=True)
    OUT_B64.write_text(b64, encoding="ascii")
    print(f"Wrote {OUT_B64} ({SIZE}x{SIZE} PNG-32 halftone {DOT_GRID}x{DOT_GRID}, {len(raw)/1024:.1f} KB raw, {len(b64)/1024:.1f} KB b64)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
