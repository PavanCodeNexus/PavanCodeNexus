"""Generate a stylized cobalt-blue & deep-navy halftone dot portrait on cream
from assets/source/photo.{jpg,jpeg,png,webp}, saved as base64 in data/portrait_b64.txt.

Not a raw photo: renders a crisp geometric halftone artwork that matches
the hero card's #0B3DFF / #0A1640 / #FAF8F3 palette while keeping the
subject clearly recognizable.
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
OUT_PREVIEW = SOURCE_DIR / "portrait_final_crop.jpg"

SIZE = 400      # crisp retina resolution inside 232x232 hero frame, compact PNG
DOT_GRID = 68   # 68x68 halftone dots — unmistakably recognizable, unmistakably stylized
BG_CREAM = (248, 246, 240)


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


def render_cobalt_halftone(rgb_img: Image.Image) -> Image.Image:
    cropped = ImageOps.fit(rgb_img, (SIZE, SIZE), method=Image.LANCZOS, centering=(0.52, 0.36))
    gray = cropped.convert("L")
    gray = ImageEnhance.Contrast(gray).enhance(1.16)
    gray = gray.filter(ImageFilter.UnsharpMask(radius=2.0, percent=135, threshold=2))

    small = gray.resize((DOT_GRID, DOT_GRID), Image.LANCZOS)
    arr = np.asarray(small, dtype=np.float32) / 255.0
    darkness = 1.0 - np.power(arr, 0.90)

    canvas = Image.new("RGB", (SIZE, SIZE), BG_CREAM)
    draw = ImageDraw.Draw(canvas)
    step = SIZE / DOT_GRID
    max_r = step * 0.50

    for row in range(DOT_GRID):
        for col in range(DOT_GRID):
            val = float(darkness[row, col])
            r = max_r * float(np.sqrt(max(0.0, val)))
            if r < 0.35:
                continue
            cx = (col + 0.5) * step
            cy = (row + 0.5) * step
            # Smooth cobalt (#0B3DFF) -> deep navy (#0A1640) duotone ramp
            t = min(1.0, val * 1.15)
            cr = int(11 * (1.0 - t) + 10 * t)
            cg = int(61 * (1.0 - t) + 22 * t)
            cb = int(255 * (1.0 - t) + 64 * t)
            draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(cr, cg, cb))

    return canvas


def main() -> int:
    photo = find_photo()
    if photo is None:
        print(f"No photo in {SOURCE_DIR}. Keeping existing {OUT_B64.name} if present.")
        return 0

    rgb = Image.open(photo).convert("RGB")
    art = render_cobalt_halftone(rgb)
    art.save(OUT_PREVIEW, format="JPEG", quality=90, optimize=True)

    # Quantize to 16-color indexed PNG for razor-sharp dots & compact base64 (< 95 KB)
    art_q = art.quantize(colors=16, method=Image.Quantize.MEDIANCUT)
    buf = io.BytesIO()
    art_q.save(buf, format="PNG", optimize=True)
    raw = buf.getvalue()
    b64 = base64.b64encode(raw).decode("ascii")

    OUT_B64.parent.mkdir(parents=True, exist_ok=True)
    OUT_B64.write_text(b64, encoding="ascii")
    print(f"Wrote {OUT_B64} ({SIZE}x{SIZE} PNG-16 halftone {DOT_GRID}x{DOT_GRID}, {len(raw)/1024:.1f} KB raw, {len(b64)/1024:.1f} KB b64)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
