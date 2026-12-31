"""Turn assets/source/photo.{jpg,jpeg,png,webp} into ASCII text at data/portrait.txt.

Supports both:
- dark background photos (light-on-dark ramp for navy frame in hero.svg)
- light background photos (dark-on-cream ramp)
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter, ImageOps

ROOT = Path(__file__).resolve().parent.parent
SOURCE_DIR = ROOT / "assets" / "source"
OUT = ROOT / "data" / "portrait.txt"

COLS = 72
ROWS = 36
FONT_SIZE = 6.0
CHAR_WIDTH_RATIO = 0.6   # JetBrains Mono advance width / font-size
LINE_HEIGHT_RATIO = 1.2  # line-height / font-size

# Dark-to-dense ramp (for dark/navy portrait panel: shadows -> spaces, lit face -> dense chars)
RAMP_LIGHT_ON_DARK = " .:-=+*#%@"
# Dark-to-light ramp (for light/cream background)
RAMP_DARK_ON_LIGHT = "@%#*+=-:. "

# On-screen aspect ratio of the rendered ASCII block (width / height)
TARGET_ASPECT = (COLS * FONT_SIZE * CHAR_WIDTH_RATIO) / (ROWS * FONT_SIZE * LINE_HEIGHT_RATIO)


def find_photo() -> Path | None:
    for ext in (".jpg", ".jpeg", ".png", ".webp"):
        candidate = SOURCE_DIR / f"photo{ext}"
        if candidate.exists():
            return candidate
    if SOURCE_DIR.exists():
        for p in sorted(SOURCE_DIR.iterdir()):
            if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp") and not p.name.startswith("debug_"):
                return p
    return None


def crop_to_aspect(img: Image.Image, target_aspect: float, center_y: float = 0.4) -> Image.Image:
    """Center-crop image to target_aspect (width / height) before resizing."""
    w, h = img.size
    current_aspect = w / h

    if current_aspect > target_aspect:
        new_w = int(round(h * target_aspect))
        left = (w - new_w) // 2
        return img.crop((left, 0, left + new_w, h))
    elif current_aspect < target_aspect:
        new_h = int(round(w / target_aspect))
        max_top = h - new_h
        top = int(round(max_top * center_y))
        top = max(0, min(top, max_top))
        return img.crop((0, top, w, top + new_h))
    return img


def is_dark_background(gray: Image.Image) -> bool:
    arr = np.asarray(gray, dtype=np.float32)
    h, w = arr.shape
    patch = max(12, min(h, w) // 16)
    corners = np.concatenate([
        arr[:patch, :patch].ravel(),
        arr[:patch, -patch:].ravel(),
    ])
    return float(np.median(corners)) < 110.0


def main() -> int:
    photo = find_photo()
    if photo is None:
        print(f"No photo in {SOURCE_DIR}. Skipping portrait.")
        return 0

    gray = Image.open(photo).convert("L")
    gray = crop_to_aspect(gray, TARGET_ASPECT, center_y=0.4)
    dark_bg = is_dark_background(gray)

    # Mild sharpening before downsampling makes eyes/brows/nose noticeably crisper
    gray = gray.filter(ImageFilter.UnsharpMask(radius=2.0, percent=135, threshold=3))
    gray = ImageOps.autocontrast(gray, cutoff=1)
    gray = gray.resize((COLS, ROWS), Image.LANCZOS)

    arr = np.asarray(gray, dtype=np.float32) / 255.0
    if dark_bg:
        # Lift black floor cleanly so dark studio wall drops to empty space
        # while midtones and facial highlights retain crisp contrast
        black_floor = 0.24
        arr = np.clip((arr - black_floor) / (1.0 - black_floor), 0.0, 1.0)
        arr = np.power(arr, 0.92)
        ramp = RAMP_LIGHT_ON_DARK
    else:
        arr = np.power(arr, 0.95)
        ramp = RAMP_DARK_ON_LIGHT

    idx = np.clip((arr * (len(ramp) - 1)).round().astype(int), 0, len(ramp) - 1)
    lines = ["".join(ramp[i] for i in row).rstrip() for row in idx]

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    mode = "light-on-navy" if dark_bg else "dark-on-cream"
    print(f"Wrote {OUT} ({COLS}x{ROWS}, aspect {TARGET_ASPECT:.2f}, mode={mode})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
