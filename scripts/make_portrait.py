"""Turn assets/source/photo.{jpg,jpeg,png,webp} into ASCII text at data/portrait.txt.

Produces a crisp dark-on-cream ASCII portrait for hero.svg.
When a photo has a uniform dark studio background, it removes the smooth
wall gradient via border flood-fill so the face, hair, eyes, brows,
mustache, and collar render cleanly in dark ink on the cream card.
"""
import sys
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter, ImageOps

ROOT = Path(__file__).resolve().parent.parent
SOURCE_DIR = ROOT / "assets" / "source"
OUT = ROOT / "data" / "portrait.txt"

COLS = 78
ROWS = 39
FONT_SIZE = 5.5
CHAR_WIDTH_RATIO = 0.6   # JetBrains Mono advance width / font-size
LINE_HEIGHT_RATIO = 1.2  # line-height / font-size

# Dark-to-light ramp: dark hair/eyes/brows/mustache -> dense chars, skin/bg -> light/empty
RAMP = "@%#*+=-:. "

# On-screen aspect ratio of the rendered ASCII block (width / height)
TARGET_ASPECT = (COLS * FONT_SIZE * CHAR_WIDTH_RATIO) / (ROWS * FONT_SIZE * LINE_HEIGHT_RATIO)


def find_photo() -> Path | None:
    for ext in (".jpg", ".jpeg", ".png", ".webp"):
        candidate = SOURCE_DIR / f"photo{ext}"
        if candidate.exists():
            return candidate
    if SOURCE_DIR.exists():
        for p in sorted(SOURCE_DIR.iterdir()):
            if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp") and not p.name.startswith(("debug_", "preview_", "final_")):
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


def remove_uniform_dark_wall(rgb_img: Image.Image) -> Image.Image | None:
    """Remove a smooth dark studio wall using a bilinear border-sampled wall model."""
    arr = np.asarray(rgb_img, dtype=np.float32)
    h, w, _ = arr.shape
    patch = max(16, min(h, w) // 10)

    corners = np.concatenate([
        arr[:patch, :patch].reshape(-1, 3),
        arr[:patch, -patch:].reshape(-1, 3),
    ], axis=0)
    bg_lum = float(0.299 * np.median(corners[:, 0]) + 0.587 * np.median(corners[:, 1]) + 0.114 * np.median(corners[:, 2]))
    bg_std = float(np.std(corners))
    if bg_lum > 105.0 or bg_std > 28.0:
        return None  # light or textured background; keep as-is

    # Sample wall color left, top-right, and mid-right to track gentle light falloff
    wall_l = np.median(arr[int(h * 0.05):int(h * 0.30), int(w * 0.03):int(w * 0.16)].reshape(-1, 3), axis=0)
    wall_r = np.median(arr[int(h * 0.05):int(h * 0.30), int(w * 0.83):int(w * 0.96)].reshape(-1, 3), axis=0)
    wall_mr = np.median(arr[int(h * 0.35):int(h * 0.60), int(w * 0.83):int(w * 0.96)].reshape(-1, 3), axis=0)

    tx = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :, None]
    ty = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None, None]
    wall_top = wall_l[None, None, :] * (1.0 - tx) + wall_r[None, None, :] * tx
    wall_mid = wall_l[None, None, :] * (1.0 - tx) + wall_mr[None, None, :] * tx
    wall_field = wall_top * (1.0 - 0.5 * ty) + wall_mid * (0.5 * ty)

    dist = np.linalg.norm(arr - wall_field, axis=2)

    # Low-res flood fill from top, left, and right borders (tight threshold protects hair & jacket)
    scale = 4
    sh, sw = h // scale, w // scale
    sd = np.asarray(
        Image.fromarray(np.clip(dist, 0, 255).astype(np.uint8)).resize((sw, sh), Image.BILINEAR),
        dtype=np.float32,
    )
    is_bg = sd < 15.0

    visited = np.zeros((sh, sw), dtype=bool)
    q: deque[tuple[int, int]] = deque()
    for x in range(sw):
        if is_bg[0, x]:
            visited[0, x] = True
            q.append((0, x))
    for y in range(int(sh * 0.78)):
        if is_bg[y, 0] and not visited[y, 0]:
            visited[y, 0] = True
            q.append((y, 0))
        if is_bg[y, sw - 1] and not visited[y, sw - 1]:
            visited[y, sw - 1] = True
            q.append((y, sw - 1))

    while q:
        cy, cx = q.popleft()
        for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
            if 0 <= ny < sh and 0 <= nx < sw and not visited[ny, nx] and is_bg[ny, nx]:
                visited[ny, nx] = True
                q.append((ny, nx))

    mask_im = Image.fromarray((visited.astype(np.uint8) * 255)).resize((w, h), Image.BILINEAR)
    mask_im = mask_im.filter(ImageFilter.GaussianBlur(radius=2))
    alpha = np.asarray(mask_im, dtype=np.float32) / 255.0

    cleaned = arr * (1.0 - alpha[:, :, None]) + 255.0 * alpha[:, :, None]
    return Image.fromarray(np.clip(cleaned, 0, 255).astype(np.uint8))


def main() -> int:
    photo = find_photo()
    if photo is None:
        print(f"No photo in {SOURCE_DIR}. Skipping portrait.")
        return 0

    rgb = Image.open(photo).convert("RGB")
    rgb = crop_to_aspect(rgb, TARGET_ASPECT, center_y=0.4)

    cleaned = remove_uniform_dark_wall(rgb)
    if cleaned is not None:
        gray = cleaned.convert("L")
        print(f"Removed uniform dark studio wall in {photo.name} (dark-on-cream mode).")
    else:
        gray = rgb.convert("L")

    gray = gray.filter(ImageFilter.UnsharpMask(radius=1.8, percent=120, threshold=3))
    gray = ImageOps.autocontrast(gray, cutoff=1)
    gray = gray.resize((COLS, ROWS), Image.LANCZOS)

    arr = np.asarray(gray, dtype=np.float32) / 255.0
    arr = np.power(arr, 1.15)  # crisp dark hair, brows, eyes, mustache on cream
    idx = np.clip((arr * (len(RAMP) - 1)).round().astype(int), 0, len(RAMP) - 1)
    lines = ["".join(RAMP[i] for i in row).rstrip() for row in idx]

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {OUT} ({COLS}x{ROWS}, aspect {TARGET_ASPECT:.2f})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
