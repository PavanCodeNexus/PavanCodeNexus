# GitHub Profile README: Technical Requirements Document (TRD)

Companion to [PRD.md](PRD.md) for **Pavan B C** (`PavanCodeNexus`).

## 2.1 Architecture

A scheduled GitHub Action runs Python scripts that pull stats from the GitHub GraphQL API (including private contributions via `GH_STATS_TOKEN`), render SVG cards using Jinja2 templates, save them to `assets/`, and commit changed outputs. `README.md` embeds those SVGs.

## 2.2 Tech Stack

- **Language**: Python 3.11+
- **Runtime libraries (`requirements.txt`)**: `requests`, `jinja2`, `python-dateutil`, `fonttools`, `brotli` (kept so the Action can subset fonts if needed).
- **Local-only libraries (`requirements-dev.txt`)**: `pillow`, `numpy` (used only by `scripts/make_portrait.py`).
- **CI**: GitHub Actions on `ubuntu-latest`.
- **Fonts**: `Instrument Serif` (regular + italic) and `JetBrains Mono`, open-source, stored in `fonts/`.
- **Output**: SVG files in `assets/`.

## 2.3 Data Flow

1. The Action starts on schedule (`00:30 UTC` / `06:00 IST`), manual `workflow_dispatch`, or push to `scripts/**`, `data/content.json`, `data/portrait.txt`, or `fonts/**`.
2. Check that `GH_STATS_TOKEN` is present; fail immediately with a clear error message if missing.
3. `scripts/fetch_stats.py` queries the GitHub GraphQL API for the last 365 days ending today in `Asia/Kolkata` (`+05:30`), plus non-fork public repository count.
4. `scripts/stats_utils.py` computes:
   - Total contributions
   - Current streak (if *today* in IST has `0` contributions, start counting backward from *yesterday*)
   - Longest streak
   - Active days out of 365
   - Busiest day (date + count)
   - Monthly totals for the **last 12 calendar months** (dropping any partial 13th oldest month)
   - Heatmap quartile thresholds across non-zero contribution days
5. Results are saved to `data/stats.json`.
6. `scripts/render_cards.py` reads `data/stats.json`, `data/content.json`, and optional `data/portrait.txt`, renders Jinja2 templates, and writes SVGs to `assets/`.
7. The Action stages only `assets/*.svg` and `data/stats.json`, commits if changed, and pushes.

## 2.4 GitHub API Details

- **Endpoint**: `https://api.github.com/graphql`
- **Auth**: Requires `GH_STATS_TOKEN` repository secret (classic PAT with `read:user` scope) so private contributions are included. If missing, exit non-zero with a clear message (no silent fallback to `GITHUB_TOKEN`).
- **Window**: Explicit ISO `DateTime` variables `$from` and `$to` computed in `Asia/Kolkata` (`+05:30`), covering the last 365 days ending today in IST.
- **Query**:
  - `user(login: "PavanCodeNexus")`
  - `contributionsCollection(from: $from, to: $to) { contributionCalendar { totalContributions weeks { contributionDays { date contributionCount } } } }`
  - `repositories(privacy: PUBLIC, isFork: false) { totalCount }`

## 2.5 SVG Rendering Rules

- Each card is its own SVG with a fixed `viewBox` (`830` wide for full-width cards) so it scales cleanly on mobile.
- Card surface: `#FAF8F3` fill, `rx="16"`, `1px` stroke `#DFDBD0`, no drop-shadow filters that GitHub may strip.
- **Fonts**: Embed subsetted `woff2` fonts (`Instrument Serif`, `JetBrains Mono`) as base64 `@font-face` inside SVGs.
  - **Stage 2 verification**: Test `hero.svg` in the **GitHub mobile app** immediately after generating it. If embedded fonts fail to render on mobile, convert the hero headline (`Pavan B C`) to SVG `<path>` outlines using `fonttools`.
- **Heatmap**: 53 columns × 7 rows of rounded squares. Five color levels derived from **quartiles of non-zero days** (0 = light cream-grey, then Q1, Q2, Q3, Q4 ramping through blue `#0B3DFF` to deep navy `#0A1640`).
- **Bar chart**: 12 bars covering the most recent **12 calendar months**; current month in `#0B3DFF`, previous months in near-black (`#0A1640`).
- All text escaped for XML.

## 2.6 Generated Cards

- `assets/hero.svg`: Role label, `"Pavan"` (navy serif) + `"B C"` (blue italic), tagline, profile link, optional ASCII portrait.
- `assets/proof-of-work.svg`: 12-month heatmap with month labels, legend, and `"Refreshed every morning"` caption.
- `assets/stats.svg`: Total contributions, 12-month bars, current & longest streak, active days, busiest day.
- `assets/tile-now-building.svg`, `assets/tile-build.svg`, `assets/tile-hello.svg`: Three colored highlight tiles with short, large text.
- `assets/project-card-1.svg` … `assets/project-card-6.svg`: One per project from `data/content.json`, laid out in a **2 columns × 3 rows** grid in `README.md`.

## 2.7 Data File Contract (`data/content.json`)

Top-level keys:
- `profile`: `name`, `first_name`, `accent_name`, `username`, `role_label`, `tagline`, `college`, `github_url`, `portfolio_url`, `linkedin_url`
- `now_building`: `label`, `title`, `subtitle`
- `build_tile`: `label`, `subtitle` *(count is populated dynamically from `stats.json`)*
- `say_hello`: `label`, `title`, `subtitle`
- `projects`: list of 6 objects with `name`, `description`, `accent_color`, `repo_url`

Pavan edits only `data/content.json` to change copy or links.

## 2.8 GitHub Action

- **File**: `.github/workflows/update-profile.yml`
- **Triggers**: Daily cron `"30 0 * * *"` (`06:00 IST`), `workflow_dispatch`, and `push` on `scripts/**`, `data/content.json`, `data/portrait.txt`, `fonts/**`.
- **Permissions**: `contents: write`.
- **Concurrency**: Group `update-profile`, `cancel-in-progress: false`.
- **Secret guard**: Explicitly verifies `secrets.GH_STATS_TOKEN` is non-empty and fails with a clear error message if missing.
- **Commit step**: Stages only `assets/*.svg` and `data/stats.json`.

## 2.9 Error Handling

- Missing `GH_STATS_TOKEN` or API failure exits non-zero with a clear message and leaves previous SVGs untouched.
- Invalid `data/content.json` reports the exact missing or malformed key.
- Retry GraphQL API calls up to 3 times with a short backoff delay.

## 2.10 Testing

- `python scripts/build.py` writes all SVGs and prints their file sizes.
- `data/stats.sample.json` allows offline testing of `stats_utils.py` and `render_cards.py` (including 0-today streak test and quartile bucket test).
- Inspect every SVG in a desktop browser and test `hero.svg` in the GitHub mobile app at Stage 2.

## 2.11 ASCII Portrait Pipeline

- **Input**: Pavan places a photo at `assets/source/photo.jpg` (git-ignored by default).
- **Photo guidance**: Head and shoulders, face centered, plain background, even lighting, at least 800 px tall.
- **Script**: `scripts/make_portrait.py` (uses `pillow` and `numpy` from `requirements-dev.txt`).
  - Converts to grayscale, applies autocontrast (`cutoff=2`) and mild gamma (`0.9`).
  - Computes the portrait's on-screen aspect ratio from `COLS`, `ROWS`, character advance ratio (`0.6`), and line height (`1.2`).
  - Center-crops the photo to that exact on-screen aspect ratio (with slight upward bias `0.4` for head-and-shoulders) **before** resizing to `60×30` characters, preventing any cutting or stretching.
  - Maps brightness to `@%#*+=-:. ` (dark to light) and writes `data/portrait.txt`.
- **Rendering**: `hero.svg.j2` renders each row as a `<text>` element with `xml:space="preserve"` in JetBrains Mono at `~7 px`, color `#555`.
- **Fallback**: If `assets/source/photo.jpg` is missing (current default), `make_portrait.py` exits `0` with a notice and `hero.svg` renders cleanly without a portrait.
- **Size limit**: `hero.svg` must stay under 200 KB.

## 2.12 Security

- No secrets in code or repository.
- Pin GitHub Action major versions.
- Scripts write only inside `assets/` and `data/`.
- Workflow commits only `assets/*.svg` and `data/stats.json`.
