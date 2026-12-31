# GitHub Profile README: PRD, TRD and Structure

Project for Pavan B C (GitHub: PavanCodeNexus). Hand this document to the coding agent as the single source of truth.

## 1. PRD (Product Requirements)

### 1.1 Goal

Build a GitHub profile README that looks like a designed landing page, not a plain Markdown file. A recruiter or a new visitor should understand who Pavan is, what he builds, and how to reach him within ten seconds.

### 1.2 Target visitors

- Recruiters and hiring managers skimming profiles.
- Hackathon teammates and organizers.
- Other students and developers who find his repos.

### 1.3 Identity content

- Name: Pavan B C
- GitHub username: PavanCodeNexus
- Role label (small caps line on hero card): CSE STUDENT & AI BUILDER
- Tagline: Stay curious and explore the unknown.
- Education: Computer Science Engineering, Dayananda Sagar Academy of Technology and Management (DSATM), Bengaluru.
- Links: GitHub, portfolio at pavancodenexus.github.io/portfolio, LinkedIn (URL goes in data/content.json under profile.linkedin\_url; Pavan will supply it, and until then the agent uses the placeholder https://www.linkedin.com/in/REPLACE-ME and the Say hello tile still renders).

### 1.4 Visual style

- Cream card backgrounds (about #FAF8F3) with soft rounded corners and a thin light border.
- One strong blue accent (about #0B3DFF), a deep navy (about #0A1640) and a soft periwinkle (about #8FA3FF) for the three highlight tiles.
- Serif display font for big headings with an italic accent word. Clean sans or mono font for small labels and body text.
- Dark page background is GitHub’s own dark mode, so cards must look good on both dark and light themes.
- Small uppercase mono labels with a little blue square bullet, like “CSE STUDENT & AI BUILDER”.

### 1.5 Sections, in order

1. Hero card: small role label, name in big serif with the second word in blue italic, tagline, profile link. ASCII-style portrait of Pavan on the right side of the card, required in version one, generated from his photo (see TRD 2.12).
2. Proof of work card: a contribution heatmap of the last 12 months, with the caption “Refreshed every morning”.
3. Stats card: total contributions in the last 12 months, a monthly bar chart with the current month highlighted in blue, current streak and longest streak, days with a contribution out of 365, and the busiest day.
4. Three highlight tiles: Now building (blue), Build (navy, shows total public repo count), Say hello (periwinkle, links to LinkedIn).
5. What I’m building: a grid of project cards, each with a colored square bullet, project name and a one-line description.
6. Footer line with links.

### 1.6 Projects to feature (Pavan’s chosen six)

- UPTIME: AI-assisted technician dispatch platform.
- Skills Shift: AI-powered course finder for college students. It ranks the best YouTube videos using a Groq LLM and builds study notes for placement preparation.
- Stock AI Agent: multi-agent platform for the Indian stock market, with market screening, portfolio tracking and investment research.
- Varsha Twin: physics-guided neural climate digital twin of India, with ten-day monsoon forecasting and what-if simulation. Built for the Yugaantar DevForge hackathon.
- AskAnything: multimodal RAG assistant that takes PDFs, URLs, YouTube links, images and voice, with multilingual answers and confidence scores.
- Niyam: agentic AI that finds new rules and regulations from news, official announcements and gazettes, explains them in simple language, and alerts users to the state and central rules that affect them.

Pavan can reorder or swap these. The agent should read them from a single data file (see TRD).

### 1.7 Functional requirements

- FR1: All visuals are generated as SVG files by a Python script. No external image services at view time.
- FR2: Stats come from the GitHub GraphQL API for the user PavanCodeNexus.
- FR3: A GitHub Action reruns the script every morning and commits changed files.
- FR4: The README only references the generated SVGs and plain Markdown links, so it renders on github.com and in the mobile app.
- FR5: Project cards and tile text come from a single data file, so Pavan edits text without touching code.
- FR6: The script must not crash if the API fails. It keeps the last good SVGs and exits with a clear error.

### 1.8 Non-functional requirements

- Each SVG under 200 KB.
- Total README load feels instant on mobile.
- No secrets in the repo. Use the built-in GITHUB\_TOKEN in the Action.
- Looks fine at phone width, around 400 px, and at desktop width, 830 px.

### 1.9 Success criteria

- Profile page shows the full design on desktop and the GitHub mobile app.
- The Action runs daily with a green check.
- Changing one line in the data file and rerunning updates the right card.

### 1.10 Out of scope for version one

- Animated SVGs.
- A blog feed.
- Spotify or music widgets.
- A color portrait or a photo embedded as a normal image. The portrait is ASCII art only.

## 2. TRD (Technical Requirements)

### 2.1 Architecture in one line

A scheduled GitHub Action runs a Python script that pulls stats from the GitHub GraphQL API, renders SVG cards using Jinja2 templates, saves them to the assets folder, and commits them. The README embeds those SVGs.

### 2.2 Tech stack

- Language: Python 3.11 or newer.
- Libraries: requests for the API, Jinja2 for SVG templates, python-dateutil for date math. No heavy graphics libraries. SVG is plain text.
- CI: GitHub Actions on ubuntu-latest.
- Fonts: one serif display font (for example Instrument Serif or Fraunces) and one mono font (for example JetBrains Mono or IBM Plex Mono), both open source, stored in the fonts folder.
- Output: SVG files in assets.

### 2.3 Data flow

1. The Action starts on schedule or by manual trigger.
2. fetch\_stats.py calls the GraphQL API for the contribution calendar, total contributions, public repo count and top repositories.
3. The script computes current streak, longest streak, days with a contribution, busiest day and a per-month total.
4. Results are saved to data/stats.json.
5. render\_cards.py reads stats.json and data/content.json, fills the SVG templates and writes the files in assets.
6. The Action commits changed files with a bot message and pushes.

### 2.4 GitHub API details

- Endpoint: https://api.github.com/graphql
- Query: user(login: “PavanCodeNexus”) with contributionsCollection { contributionCalendar { totalContributions weeks { contributionDays { date contributionCount } } } } and repositories(privacy: PUBLIC) { totalCount }.
- Auth: the Action’s built-in GITHUB\_TOKEN may only see public data for the profile. If private contribution counts are needed, Pavan adds a personal access token with read:user scope as a repository secret named GH\_STATS\_TOKEN. Never commit tokens.
- Window: the last 365 days, ending today in Asia/Kolkata time.

### 2.5 SVG rendering rules

- Each card is its own SVG with a fixed viewBox, 830 wide, so it scales on mobile.
- GitHub strips external resources from images in READMEs. So fonts must be embedded in the SVG as base64 @font-face, or converted to paths. Embed subsetted woff2 fonts to keep files small.
- Use rounded rectangles for cards (radius about 16), a one pixel border, and no drop shadows that depend on filters GitHub may block.
- Heatmap: 53 columns by 7 rows of small rounded squares. Five color levels from light grey-cream to deep navy, with blue in the middle.
- Bar chart: twelve bars, one per month, current month in the blue accent, others in near black.
- Text must be escaped for XML.
- Provide light and dark variants only if time allows. Version one uses cream cards, which read well on both themes.

### 2.6 Cards the script generates

- hero.svg: role label, name, tagline, profile link.
- proof-of-work.svg: heatmap with month labels and the legend.
- stats.svg: total contributions, monthly bars, streaks, active days, busiest day.
- tile-now-building.svg, tile-build.svg, tile-hello.svg: the three colored tiles.
- project-card-N.svg: one per project from content.json, generated in a loop.

### 2.7 Data file contract (data/content.json)

Keys: profile (name, role\_label, tagline, username, linkedin\_url, portfolio\_url), now\_building (title, subtitle), say\_hello (title, subtitle), projects (a list of objects with name, description, accent\_color, repo\_url). Pavan edits only this file to change text.

### 2.8 GitHub Action

- File: .github/workflows/update-profile.yml
- Triggers: schedule with a daily cron at 00:30 UTC (06:00 in India), workflow\_dispatch for manual runs, and push on the scripts, data or fonts folders.
- Permissions: contents write.
- Steps: checkout, set up Python, pip install from requirements.txt, run fetch\_stats.py, run render\_cards.py, then commit and push only if files changed.
- Use a concurrency group so two runs never overlap.

### 2.9 Error handling

- If the API call fails or returns an error, the script exits with a non-zero code and leaves the old SVGs untouched.
- If content.json is invalid, the script prints which key is wrong.
- Retry the API call up to three times with a short delay.

### 2.10 Testing

- A local run with python scripts/build.py writes all SVGs and prints their sizes.
- A sample data/stats.sample.json lets the render step be tested without network access.
- Open each SVG in a browser and in the GitHub mobile app to check text clipping.

### 2.12 ASCII portrait pipeline

- Input: Pavan puts one photo at assets/source/photo.jpg. By default assets/source is listed in .gitignore, so the photo is not published. Ask Pavan before committing any photo.
- Photo guidance: head and shoulders, face centered, plain background, even light, at least 800 pixels tall.
- Script: scripts/make\_portrait.py using Pillow and numpy. Steps: open the image, convert to grayscale, boost contrast with autocontrast and a mild gamma, resize to about 90 columns by 45 rows (text cells are about twice as tall as wide), map each pixel brightness to a character from a ramp such as “@%#\*+=-:. “ (dark to light, so the face reads dark on cream), and write the result to data/portrait.txt.
- Rendering: hero.svg.j2 reads data/portrait.txt and draws it as one text element per row in the mono font, size about 4 to 5 pixels, grey about #8A8A8A, in the right third of the hero card. Use xml:space="preserve" so spaces are kept.
- Fallback: if photo.jpg is missing, render the hero card without a portrait and print a warning. Never fail the build for this.
- The portrait is regenerated only when the photo changes. The daily Action reuses the committed data/portrait.txt.
- Size limit: hero.svg must stay under 200 KB.

### 2.11 Security

- No secrets in code or in the repo.
- Pin the Action versions.
- The script writes only inside assets and data.

## 3. Project Structure

The repo must be named PavanCodeNexus, public, so GitHub shows its README on the profile.

```
PavanCodeNexus/
├── .github/
│   └── workflows/
│       └── update-profile.yml
├── assets/
│   ├── source/
│   │   └── photo.jpg          (Pavan adds this, not committed by default)
│   ├── hero.svg
│   ├── proof-of-work.svg
│   ├── stats.svg
│   ├── tile-now-building.svg
│   ├── tile-build.svg
│   ├── tile-hello.svg
│   └── project-card-1.svg ... project-card-6.svg
├── data/
│   ├── content.json
│   ├── portrait.txt
│   ├── stats.json
│   └── stats.sample.json
├── docs/
│   ├── PRD.md
│   └── TRD.md
├── fonts/
│   ├── serif-display.woff2
│   └── mono.woff2
├── scripts/
│   ├── build.py
│   ├── fetch_stats.py
│   ├── make_portrait.py
│   ├── render_cards.py
│   ├── stats_utils.py
│   └── templates/
│       ├── hero.svg.j2
│       ├── heatmap.svg.j2
│       ├── stats.svg.j2
│       ├── tile.svg.j2
│       └── project.svg.j2
├── .gitignore
├── requirements.txt
└── README.md
```

### 3.1 What each part does

| Path | Purpose |
| --- | --- |
| README.md | The profile page. Only image links and a few Markdown links. |
| assets | Generated SVG cards. Never edited by hand. |
| data/content.json | Pavan’s editable text: tagline, tiles, project cards. |
| data/stats.json | Latest numbers from the GitHub API. Written by the script. |
| fonts | Open-source font files, embedded into the SVGs. |
| scripts/fetch\_stats.py | Calls the API, computes streaks and monthly totals. |
| scripts/render\_cards.py | Fills templates and writes SVGs. |
| scripts/build.py | Runs fetch then render. One command for local use. |
| scripts/templates | Jinja2 SVG templates, one per card type. |
| .github/workflows/update-profile.yml | Daily automation. |
| docs | These requirement documents, kept in the repo. |

### 3.1a New files for the portrait

| Path | Purpose |
| --- | --- |
| assets/source/photo.jpg | Pavan’s photo. Ignored by git by default. |
| data/portrait.txt | The ASCII portrait text. Written by make\_portrait.py and committed. |
| scripts/make\_portrait.py | Converts the photo to ASCII. Full code is in section 3.4. |

### 3.2 Dependencies (requirements.txt)

requests, jinja2, python-dateutil, fonttools with brotli (only to subset fonts), pillow and numpy (only for the portrait script).

### 3.3 README.md layout

The README stacks these in order, each as a centered image, with a link where it makes sense: hero, proof of work, stats, a row of the three tiles, a heading “What I’m building”, then the project cards in a grid of two or three per row, and a last line with GitHub, portfolio and LinkedIn links. Use an HTML table or picture tags for the tile row and the project grid, since plain Markdown cannot place images side by side.

### 3.4 Starter files

The agent creates these files first, exactly as written, then builds on them. Pavan edits only content.json and adds the photo.

#### data/content.json

```json
{
  "profile": {
    "name": "Pavan B C",
    "first_name": "Pavan",
    "accent_name": "CodeNexus",
    "username": "PavanCodeNexus",
    "role_label": "CSE STUDENT & AI BUILDER",
    "tagline": "Stay curious and explore the unknown.",
    "college": "Dayananda Sagar Academy of Technology and Management, Bengaluru",
    "portfolio_url": "https://pavancodenexus.github.io/portfolio",
    "linkedin_url": "https://www.linkedin.com/in/REPLACE-ME"
  },
  "now_building": {
    "title": "AskAnything",
    "subtitle": "A multimodal RAG assistant for PDFs, links, video and voice."
  },
  "say_hello": {
    "title": "Let's talk",
    "subtitle": "Collabs, internships and big ideas. Find me on LinkedIn."
  },
  "projects": [
    {"name": "UPTIME", "description": "AI-assisted technician dispatch platform.", "accent_color": "#0B3DFF", "repo_url": "https://github.com/PavanCodeNexus"},
    {"name": "Skills Shift", "description": "AI course finder that ranks the best YouTube videos with a Groq LLM and builds notes for placement prep.", "accent_color": "#0A1640", "repo_url": "https://github.com/PavanCodeNexus"},
    {"name": "Stock AI Agent", "description": "Multi-agent platform for the Indian stock market: screening, portfolio tracking and research.", "accent_color": "#8FA3FF", "repo_url": "https://github.com/PavanCodeNexus"},
    {"name": "Varsha Twin", "description": "Physics-guided neural climate digital twin of India with 10-day monsoon forecasts and what-if simulation.", "accent_color": "#0B3DFF", "repo_url": "https://github.com/PavanCodeNexus"},
    {"name": "AskAnything", "description": "Multimodal RAG assistant: PDF, URL, YouTube, image and voice input with multilingual answers.", "accent_color": "#0A1640", "repo_url": "https://github.com/PavanCodeNexus"},
    {"name": "Niyam", "description": "Agentic AI that tracks new government rules, explains them simply and alerts users to state and central changes.", "accent_color": "#8FA3FF", "repo_url": "https://github.com/PavanCodeNexus"}
  ]
}
```

The repo\_url values are placeholders. The agent asks Pavan for each real repository link.

#### requirements.txt

```
requests>=2.31
jinja2>=3.1
python-dateutil>=2.9
fonttools>=4.50
brotli>=1.1
pillow>=10.0
numpy>=1.26
```

#### .gitignore

```
__pycache__/
*.pyc
.venv/
.env
assets/source/
.DS_Store
```

#### scripts/make\_portrait.py

```python
"""Turn assets/source/photo.jpg into ASCII text at data/portrait.txt."""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
PHOTO = ROOT / "assets" / "source" / "photo.jpg"
OUT = ROOT / "data" / "portrait.txt"

COLS = 90
ROWS = 45  # text cells are about twice as tall as wide
RAMP = "@%#*+=-:. "  # dark to light


def main() -> int:
    if not PHOTO.exists():
        print(f"No photo at {PHOTO}. Skipping portrait.")
        return 0
    img = Image.open(PHOTO).convert("L")
    img = ImageOps.autocontrast(img, cutoff=2)
    img = ImageOps.fit(img, (COLS, ROWS), method=Image.LANCZOS, centering=(0.5, 0.4))
    arr = np.asarray(img, dtype=np.float32) / 255.0
    arr = np.power(arr, 0.9)
    idx = (arr * (len(RAMP) - 1)).astype(int)
    lines = ["".join(RAMP[i] for i in row).rstrip() for row in idx]
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {OUT} ({COLS}x{ROWS})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

#### .github/workflows/update-profile.yml

```yaml
name: Update profile cards

on:
  schedule:
    - cron: "30 0 * * *"
  workflow_dispatch:
  push:
    paths:
      - "scripts/**"
      - "data/content.json"
      - "data/portrait.txt"
      - "fonts/**"

permissions:
  contents: write

concurrency:
  group: update-profile
  cancel-in-progress: false

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.11"
          cache: pip
      - run: pip install -r requirements.txt
      - run: python scripts/fetch_stats.py
        env:
          GITHUB_TOKEN: ${{ secrets.GH_STATS_TOKEN || secrets.GITHUB_TOKEN }}
      - run: python scripts/render_cards.py
      - name: Commit changes
        run: |
          git config user.name "profile-bot"
          git config user.email "profile-bot@users.noreply.github.com"
          git add assets data
          git diff --cached --quiet || git commit -m "Update profile cards"
          git push
```

## 4. Build Order for the Coding Agent

Work in these stages. Finish and verify each stage before the next. Ask Pavan to confirm after each one.

1. Stage 1, repo setup: create the folder structure, then create the starter files from section 3.4 exactly as written, and put this document in docs.
2. Stage 2, static design: build hero.svg from a template with the final fonts, colors and text, using data/portrait.txt if it exists. Show Pavan how it looks.
3. Stage 3, stats: write fetch\_stats.py and stats\_utils.py. Test streak and busiest-day logic against stats.sample.json.
4. Stage 4, cards: build the heatmap, stats card, three tiles and project cards from templates.
5. Stage 5, README: assemble README.md from the generated assets. Check it on the GitHub mobile app.
6. Stage 6, automation: add the GitHub Action, run it manually once, then confirm the daily schedule works.
7. Stage 7, polish: check phone width, file sizes, and replace placeholders such as the LinkedIn URL.

## 5. Open Items

- LinkedIn profile URL: needed from Pavan. Replace the placeholder in data/content.json.
- Portrait photo: Pavan must place one photo at assets/source/photo.jpg. Until then the hero card renders without a portrait.
- Whether to use a personal access token for private contribution counts.
- Final choice of the two fonts.

## 6. Prompt to Paste into the Coding Agent

Read this whole document. Build the GitHub profile README project exactly as described, following the build order. Work one stage at a time and stop for confirmation after each stage. Ask before choosing anything listed under Open Items. Never put secrets in the repo.
