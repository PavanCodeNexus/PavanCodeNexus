"""Prepare a crisp, cropped portrait from assets/source/photo.{jpg,jpeg,png,webp}
and save its optimized JPEG as base64 in data/portrait_b64.txt for hero.svg.
"""
from __future__ import annotations

import base64
import io
import sys
from pathlib import Path

from PIL import Image, ImageEnhance, ImageOps

ROOT = Path(__file__).resolve().parent.parent
SOURCE_DIR = ROOT / "assets" / "source"
OUT_B64 = ROOT / "data" / "portrait_b64.txt"
OUT_PREVIEW = SOURCE_DIR / "portrait_final_crop.jpg"

SIZE = 480  # crisp retina quality inside ~220x220 display frame


def find_photo() -> Path | None:
    for ext in (".jpg", ".jpeg", ".png", ".webp"):
        candidate = SOURCE_DIR / f"photo{ext}"
        if candidate.exists():
            return candidate
    if SOURCE_DIR.exists():
        for p in sorted(SOURCE_DIR.iterdir()):
            if (
                p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp")
                and not p.name.startswith(("debug_", "preview_", "final_", "portrait_final_crop"))
            ):
                return p
    return None


def main() -> int:
    photo = find_photo()
    if photo is None:
        print(f"No photo in {SOURCE_DIR}. Keeping existing {OUT_B64.name} if present.")
        return 0

    img = Image.open(photo).convert("RGB")
    # Tight head-and-shoulders square crop (removes green leaf on far left, centers face)
    img = ImageOps.fit(img, (SIZE, SIZE), method=Image.LANCZOS, centering=(0.52, 0.36))

    # Gentle studio polish: slightly brighter, richer contrast, crisp sharpness
    img = ImageEnhance.Brightness(img).enhance(1.06)
    img = ImageEnhance.Contrast(img).enhance(1.08)
    img = ImageEnhance.Color(img).enhance(1.04)
    img = ImageEnhance.Sharpness(img).enhance(1.18)

    # Save preview locally (git-ignored)
    img.save(OUT_PREVIEW, format="JPEG", quality=88, optimize=True)

    # Encode compact JPEG base64 so hero.svg stays well under 200 KB
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=84, optimize=True)
    raw = buf.getvalue()
    b64 = base64.b64encode(raw).decode("ascii")

    OUT_B64.parent.mkdir(parents=True, exist_ok=True)
    OUT_B64.write_text(b64, encoding="ascii")
    print(f"Wrote {OUT_B64} ({SIZE}x{SIZE} JPEG, {len(raw)/1024:.1f} KB raw, {len(b64)/1024:.1f} KB b64)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
