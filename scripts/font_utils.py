"""Subset local woff2 fonts and return base64 data URIs for inline SVG @font-face."""
from __future__ import annotations

import base64
import io
from functools import lru_cache
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
FONTS_DIR = ROOT / "fonts"

DEFAULT_TEXT = (
    " !\"#$%&'()*+,-./0123456789:;<=>?@"
    "ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]^_`"
    "abcdefghijklmnopqrstuvwxyz{|}~"
    "\u2014\u2013\u2019\u2026\u00b7"
)


@lru_cache(maxsize=16)
def font_to_base64_woff2(filename: str, text: str = DEFAULT_TEXT) -> str:
    """Subset a woff2 font to the given text and return a base64 string."""
    font_path = FONTS_DIR / filename
    if not font_path.exists():
        raise FileNotFoundError(f"Font file not found: {font_path}")

    font = TTFont(str(font_path))
    options = subset.Options()
    options.flavor = "woff2"
    options.desubroutinize = True
    subsetter = subset.Subsetter(options=options)
    subsetter.populate(text=text)
    subsetter.subset(font)

    buf = io.BytesIO()
    font.save(buf)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def build_hero_font_css(extra_text: str = "") -> str:
    """Return @font-face CSS block embedding Instrument Serif and JetBrains Mono."""
    chars = "".join(sorted(set(DEFAULT_TEXT + extra_text)))
    serif_reg = font_to_base64_woff2("instrument-serif-regular.woff2", chars)
    serif_ital = font_to_base64_woff2("instrument-serif-italic.woff2", chars)
    mono_reg = font_to_base64_woff2("jetbrains-mono-regular.woff2", chars)

    return "\n".join([
        "@font-face {",
        "  font-family: 'Instrument Serif';",
        "  font-style: normal;",
        "  font-weight: 400;",
        f"  src: url('data:font/woff2;base64,{serif_reg}') format('woff2');",
        "}",
        "@font-face {",
        "  font-family: 'Instrument Serif';",
        "  font-style: italic;",
        "  font-weight: 400;",
        f"  src: url('data:font/woff2;base64,{serif_ital}') format('woff2');",
        "}",
        "@font-face {",
        "  font-family: 'JetBrains Mono';",
        "  font-style: normal;",
        "  font-weight: 400;",
        f"  src: url('data:font/woff2;base64,{mono_reg}') format('woff2');",
        "}",
    ])
