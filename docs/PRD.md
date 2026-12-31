# GitHub Profile README: Product Requirements Document (PRD)

Project for **Pavan B C** (GitHub: [`PavanCodeNexus`](https://github.com/PavanCodeNexus)).

## 1. Goal

Build a GitHub profile README that looks like a designed landing page, not a plain Markdown file. A recruiter or new visitor should understand who Pavan is, what he builds, and how to reach him within ten seconds.

## 2. Target Visitors

- Recruiters and hiring managers skimming profiles.
- Hackathon teammates and organizers.
- Other students and developers who find his repos.

## 3. Identity Content

- **Name**: Pavan B C
  - Hero display: **Pavan** in navy serif (`#0A1640`), ***B C*** in blue italic (`#0B3DFF`).
- **GitHub username**: `PavanCodeNexus` (`https://github.com/PavanCodeNexus`)
- **Role label** (small caps line on hero card): `CSE STUDENT & AI BUILDER`
- **Tagline**: `Stay curious and explore the unknown.`
- **Education**: Computer Science Engineering, Dayananda Sagar Academy of Technology and Management (DSATM), Bengaluru.
- **Links**:
  - GitHub: `https://github.com/PavanCodeNexus`
  - Portfolio: `https://pavancodenexus.github.io/portfolio`
  - LinkedIn: `https://www.linkedin.com/in/pavan-b-c-313b83385` (stored in `data/content.json` under `profile.linkedin_url`).

## 4. Visual Style

- **Card surface**: Cream (`#FAF8F3`) with rounded corners (`rx="16"`) and a thin `1px` `#DFDBD0` border so cards stand out cleanly on both GitHub light mode and dark mode.
- **Accent palette**:
  - Primary blue: `#0B3DFF`
  - Deep navy: `#0A1640`
  - Soft periwinkle: `#8FA3FF`
- **Typography**:
  - Display serif: **Instrument Serif** (regular + italic) for big headings, with the accent words in blue italic.
  - Mono: **JetBrains Mono** for small uppercase labels, metadata, and ASCII portrait.
- **Small labels**: Uppercase mono labels with a small blue square bullet, e.g. `■ CSE STUDENT & AI BUILDER`.

## 5. Sections (in order)

1. **Hero card**: Role label, `"Pavan"` (navy serif) + `"B C"` (blue italic), tagline, profile link. ASCII-style portrait of Pavan on the right side (`60×30` chars, `~7 px`, `#555`), generated from `assets/source/photo.jpg`. Skipped cleanly when no photo is present yet.
2. **Proof of work card**: Contribution heatmap of the last 12 months with quartile-based colors across non-zero days, month labels, legend, and caption `"Refreshed every morning"`.
3. **Stats card**: Total contributions in the last 12 months (including private contributions), a 12-calendar-month bar chart with the current month highlighted in blue, current streak (counting back from yesterday if today is 0 at 06:00 IST), longest streak, active days out of 365, and busiest day.
4. **Three highlight tiles**:
   - **Now building** (blue `#0B3DFF`)
   - **Build** (navy `#0A1640`, shows total non-fork public repo count)
   - **Say hello** (periwinkle `#8FA3FF`, links to LinkedIn)
   - Tile copy stays short and large so it remains legible on mobile.
5. **What I'm building**: A **2 columns × 3 rows** grid of project cards, each with a colored square bullet, project name, and a concise one-line description.
6. **Footer line**: Plain Markdown links to GitHub, Portfolio, and LinkedIn.

## 6. Featured Projects (ordered)

1. **campaign-budget-agent** — `https://github.com/PavanCodeNexus/campaign-budget-agent` *(description pending confirmation from repo README)*
2. **SkillSift** — `https://github.com/PavanCodeNexus/SkillSift` — AI course finder that ranks the best YouTube videos with a Groq LLM and builds notes for placement prep.
3. **Stock AI Agent** — `https://github.com/PavanCodeNexus/stock-ai-agent` — Multi-agent platform for the Indian stock market: screening, portfolio tracking and research.
4. **Varsha Twin** — `https://github.com/PavanCodeNexus/VarshaTwin` — Physics-guided neural climate digital twin of India with 10-day monsoon forecasts and what-if simulation.
5. **AskAnything** — `https://github.com/PavanCodeNexus/AskAnything` — Multimodal RAG assistant: PDF, URL, YouTube, image and voice input with multilingual answers.
6. **Niyam** — `https://github.com/PavanCodeNexus/niyam` — Agentic AI that tracks new government rules, explains them simply and alerts users to state and central changes.

All projects and tile copy are read from `data/content.json`.

## 7. Functional Requirements

- **FR1**: All visuals are generated as SVG files by Python scripts. No external image services at view time.
- **FR2**: Stats come from the GitHub GraphQL API for `PavanCodeNexus`, including private contributions via the `GH_STATS_TOKEN` secret.
- **FR3**: A GitHub Action reruns daily at 06:00 IST (`00:30 UTC`) and commits changed SVGs and stats.
- **FR4**: `README.md` only references generated SVGs and plain Markdown links so it renders reliably on github.com and the GitHub mobile app.
- **FR5**: All editable copy (hero, tiles, projects) lives in `data/content.json`.
- **FR6**: If the API fails or `GH_STATS_TOKEN` is missing, the script exits non-zero with a clear error message and leaves the last good SVGs untouched.

## 8. Non-Functional Requirements

- Each SVG under 200 KB.
- Instant load on mobile.
- No secrets committed to the repo. Use `GH_STATS_TOKEN` repository secret (`read:user` scope) for private contributions.
- Readable at both phone width (`~400 px`) and desktop width (`830 px`).

## 9. Success Criteria

- Profile page displays cleanly on desktop and the GitHub mobile app (including Stage 2 font check).
- Daily GitHub Action completes with a green check.
- Editing one field in `data/content.json` and rebuilding updates the corresponding card.

## 10. Out of Scope for Version 1

- Animated SVGs.
- Blog feed.
- Spotify or music widgets.
- Color portrait or embedded raster photo (ASCII art only).
