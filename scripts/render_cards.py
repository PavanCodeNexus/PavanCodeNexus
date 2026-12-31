"""Render all SVG profile cards from data/content.json, data/portrait.txt, and data/stats.json."""
from __future__ import annotations

import argparse
import json
import sys
import textwrap
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path

from jinja2 import Environment, FileSystemLoader

from font_utils import build_hero_font_css

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
ASSETS_DIR = ROOT / "assets"
TEMPLATES_DIR = Path(__file__).resolve().parent / "templates"

HEATMAP_COLORS = [
    "#EAE6DC",  # 0 contributions
    "#C5D0FF",  # Q1
    "#7890FF",  # Q2
    "#0B3DFF",  # Q3 (primary blue)
    "#0A1640",  # Q4 (deep navy)
]


def load_content() -> dict:
    path = DATA_DIR / "content.json"
    if not path.exists():
        raise FileNotFoundError(f"Missing {path}")
    data = json.loads(path.read_text(encoding="utf-8"))

    for section in ("profile", "now_building", "build_tile", "say_hello", "projects"):
        if section not in data:
            raise ValueError(f"content.json is missing required key: '{section}'")

    required_profile = ("name", "first_name", "accent_name", "username", "role_label", "tagline")
    profile = data["profile"]
    for key in required_profile:
        if not profile.get(key):
            raise ValueError(f"content.json is missing required key: 'profile.{key}'")

    if not isinstance(data["projects"], list) or len(data["projects"]) == 0:
        raise ValueError("content.json 'projects' must be a non-empty list")
    return data


def load_stats(use_sample: bool = False) -> dict:
    stats_path = DATA_DIR / "stats.json"
    sample_path = DATA_DIR / "stats.sample.json"
    if use_sample or not stats_path.exists():
        if not sample_path.exists():
            raise FileNotFoundError(f"Neither {stats_path} nor {sample_path} found.")
        if not use_sample:
            print(f"Notice: {stats_path.name} not found; using {sample_path.name} for preview.")
        return json.loads(sample_path.read_text(encoding="utf-8"))
    return json.loads(stats_path.read_text(encoding="utf-8"))


def load_portrait_b64() -> str:
    path = DATA_DIR / "portrait_b64.txt"
    if not path.exists():
        print(f"Warning: {path} not found. Rendering hero.svg without portrait.")
        return ""
    return path.read_text(encoding="ascii").strip()


def make_env() -> Environment:
    return Environment(
        loader=FileSystemLoader(str(TEMPLATES_DIR)),
        autoescape=True,
        trim_blocks=True,
        lstrip_blocks=True,
    )


def write_svg(filename: str, svg_text: str) -> Path:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    out = ASSETS_DIR / filename
    out.write_text(svg_text, encoding="utf-8")
    # Fail fast if any template ever produces invalid XML
    ET.parse(str(out))
    size_kb = out.stat().st_size / 1024.0
    print(f"Wrote {out.relative_to(ROOT)} ({size_kb:.1f} KB)")
    if size_kb >= 200.0:
        print(f"WARNING: {filename} exceeds 200 KB limit!", file=sys.stderr)
    return out


def level_for_count(count: int, quartiles: list[int]) -> int:
    if count <= 0:
        return 0
    q1, q2, q3 = quartiles
    if count <= q1:
        return 1
    if count <= q2:
        return 2
    if count <= q3:
        return 3
    return 4


def render_hero(env: Environment, content: dict, font_css: str) -> None:
    profile = content["profile"]
    portrait_b64 = load_portrait_b64()
    svg = env.get_template("hero.svg.j2").render(
        profile=profile,
        portrait_b64=portrait_b64,
        font_css=font_css,
    )
    write_svg("hero.svg", svg)


def render_heatmap(env: Environment, stats: dict, font_css: str) -> None:
    weeks = stats.get("weeks", [])
    quartiles = stats.get("heatmap_quartiles", [1, 2, 3])

    cell_pitch = 14.3
    origin_x = 36.0
    origin_y = 102.0

    # Keep at most the most recent 53 columns
    weeks = weeks[-53:]
    cells = []
    month_labels = []
    last_month = None

    for col_idx, week in enumerate(weeks):
        days = week.get("contributionDays", [])
        if not days:
            continue
        x = origin_x + col_idx * cell_pitch

        # Label when a week introduces a new calendar month
        first_day_date = date.fromisoformat(days[0]["date"])
        if first_day_date.month != last_month and col_idx < len(weeks) - 1:
            month_labels.append({
                "x": round(x, 1),
                "label": first_day_date.strftime("%b"),
            })
            last_month = first_day_date.month

        for d in days:
            dt = date.fromisoformat(d["date"])
            # GitHub rows: Sun=0 .. Sat=6
            row_idx = (dt.weekday() + 1) % 7
            cnt = int(d.get("contributionCount", 0))
            lvl = level_for_count(cnt, quartiles)
            cells.append({
                "x": round(x, 1),
                "y": round(origin_y + row_idx * cell_pitch, 1),
                "color": HEATMAP_COLORS[lvl],
                "date": d["date"],
                "count": cnt,
            })

    svg = env.get_template("heatmap.svg.j2").render(
        font_css=font_css,
        month_labels=month_labels,
        cells=cells,
        legend_colors=HEATMAP_COLORS,
    )
    write_svg("proof-of-work.svg", svg)


def render_stats(env: Environment, stats: dict, font_css: str) -> None:
    months = stats.get("monthly_totals", [])
    max_val = max((m["count"] for m in months), default=1) or 1
    chart_left = 354.0
    bar_width = 26.0
    bar_gap = 11.5
    baseline_y = 224.0
    max_height = 148.0

    bars = []
    for idx, m in enumerate(months):
        cnt = int(m["count"])
        height = max(4.0, (cnt / max_val) * max_height) if cnt > 0 else 2.0
        x = chart_left + idx * (bar_width + bar_gap)
        y = baseline_y - height
        bars.append({
            "x": round(x, 1),
            "y": round(y, 1),
            "cx": round(x + bar_width / 2.0, 1),
            "height": round(height, 1),
            "count": cnt,
            "label": m["label"],
            "month": m["month"],
            "is_current": bool(m.get("is_current")),
            "color": "#0B3DFF" if m.get("is_current") else "#0A1640",
        })

    busiest_date = stats.get("busiest_day", {}).get("date", "")
    try:
        busiest_short = date.fromisoformat(busiest_date).strftime("%b %d")
    except ValueError:
        busiest_short = busiest_date

    svg = env.get_template("stats.svg.j2").render(
        font_css=font_css,
        stats=stats,
        total_formatted=f"{int(stats.get('total_contributions', 0)):,}",
        busiest_short=busiest_short,
        bars=bars,
    )
    write_svg("stats.svg", svg)


def render_tiles(env: Environment, content: dict, stats: dict, font_css: str) -> None:
    tmpl = env.get_template("tile.svg.j2")
    now = content["now_building"]
    build = content["build_tile"]
    hello = content["say_hello"]
    repo_count = int(stats.get("public_repo_count", 0))

    tiles = [
        {
            "filename": "tile-now-building.svg",
            "label": now.get("label", "NOW BUILDING"),
            "title": now.get("title", ""),
            "subtitle_lines": textwrap.wrap(now.get("subtitle", ""), width=26)[:2],
            "bg_color": "#0B3DFF",
            "border_color": "#0B3DFF",
            "glow_color": "#FFFFFF",
            "text_color": "#FFFFFF",
            "label_color": "#DCE4FF",
            "sub_color": "#E6ECFF",
            "bullet_color": "#FFFFFF",
            "inner_stroke_opacity": "0.28",
            "title_size": 62,
            "title_y": 100,
            "sheen_delay": "0.4",
            "rise_delay": "0.32",
            "effect": "radar",
        },
        {
            "filename": "tile-build.svg",
            "label": build.get("label", "BUILD"),
            "title": str(repo_count),
            "subtitle_lines": textwrap.wrap(build.get("subtitle", "Public non-fork repos."), width=26)[:2],
            "bg_color": "#0A1640",
            "border_color": "#0A1640",
            "glow_color": "#8FA3FF",
            "text_color": "#FFFFFF",
            "label_color": "#DCE4FF",
            "sub_color": "#E6ECFF",
            "bullet_color": "#8FA3FF",
            "inner_stroke_opacity": "0.24",
            "title_size": 76,
            "title_y": 104,
            "sheen_delay": "1.4",
            "rise_delay": "0.42",
            "effect": "orbit",
        },
        {
            "filename": "tile-hello.svg",
            "label": hello.get("label", "SAY HELLO"),
            "title": hello.get("title", "Let's talk"),
            "subtitle_lines": textwrap.wrap(hello.get("subtitle", ""), width=26)[:2],
            "bg_color": "#8FA3FF",
            "border_color": "#8FA3FF",
            "glow_color": "#FFFFFF",
            "text_color": "#0A1640",
            "label_color": "#1E2D6B",
            "sub_color": "#1A2552",
            "bullet_color": "#0A1640",
            "inner_stroke_opacity": "0.35",
            "title_size": 58,
            "title_y": 100,
            "sheen_delay": "2.4",
            "rise_delay": "0.52",
            "effect": "halo",
        },
    ]

    for tile in tiles:
        svg = tmpl.render(font_css=font_css, **tile)
        write_svg(tile["filename"], svg)

    # Also render edge-to-edge 830px combined tiles row (zero table borders on mobile)
    row_svg = env.get_template("tiles-row.svg.j2").render(
        font_css=font_css,
        now=now,
        build=build,
        hello=hello,
        repo_count=repo_count,
        now_sub=textwrap.wrap(now.get("subtitle", ""), width=26)[:2],
        build_sub=textwrap.wrap(build.get("subtitle", "Public non-fork repos."), width=26)[:2],
        hello_sub=textwrap.wrap(hello.get("subtitle", ""), width=26)[:2],
    )
    write_svg("tiles-row.svg", row_svg)


def render_heading(env: Environment, font_css: str) -> None:
    tmpl = env.get_template("heading.svg.j2")
    # Light theme: navy serif + primary blue italic
    write_svg(
        "heading-building-light.svg",
        tmpl.render(
            font_css=font_css,
            main_color="#0A1640",
            accent_color="#0B3DFF",
            rule_color="#DFDBD0",
        ),
    )
    # Dark theme: crisp off-white serif + luminous periwinkle-blue italic
    write_svg(
        "heading-building-dark.svg",
        tmpl.render(
            font_css=font_css,
            main_color="#F4F6FB",
            accent_color="#7B93FF",
            rule_color="#2A3142",
        ),
    )


def render_projects(env: Environment, content: dict, font_css: str) -> None:
    tmpl = env.get_template("project.svg.j2")
    for idx, project in enumerate(content["projects"], start=1):
        desc_lines = textwrap.wrap(project.get("description", ""), width=39)[:2]
        svg = tmpl.render(
            font_css=font_css,
            project=project,
            index_label=f"{idx:02d}",
            desc_lines=desc_lines,
            anim_delay=f"{(idx - 1) * 0.9:.2f}",
            rise_delay=f"{0.64 + (idx - 1) * 0.08:.2f}",
        )
        write_svg(f"project-card-{idx}.svg", svg)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", choices=["hero"], help="Render only a specific card")
    parser.add_argument("--sample", action="store_true", help="Use data/stats.sample.json")
    args = parser.parse_args()

    try:
        content = load_content()
        font_css = build_hero_font_css(json.dumps(content))
        env = make_env()

        if args.only == "hero":
            render_hero(env, content, font_css)
            return 0

        stats = load_stats(use_sample=args.sample)
        render_hero(env, content, font_css)
        render_heatmap(env, stats, font_css)
        render_stats(env, stats, font_css)
        render_tiles(env, content, stats, font_css)
        render_heading(env, font_css)
        render_projects(env, content, font_css)
        return 0
    except Exception as exc:
        print(f"Error rendering cards: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
