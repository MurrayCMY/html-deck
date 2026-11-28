# html-deck

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB.svg)](requirements.txt)
[![CI](https://github.com/MurrayCMY/html-deck/actions/workflows/test.yml/badge.svg)](https://github.com/MurrayCMY/html-deck/actions/workflows/test.yml)

[中文说明 (README_zh.md)](README_zh.md)

**One offline `.html` file that presents, edits, and exports to watermarked PDF—built as an AI-agent skill.**

![html-deck demo](docs/demo.gif)

An AI agent writes clean `<section class="s">` slide fragments using a restrained CSS component library. `html-deck` handles everything else: presentation runtime, font subsetting, base64 image embedding, automated layout/overflow QA, Studio Presenter Console, in-browser editing, PPTX import, and watermarked PDF export.

---

## Why Single-File HTML Decks?

- **Zero dependencies to view:** Double-click one `.html` file in Chrome, Safari, Edge, or mobile WeChat—completely offline, consistent typography across macOS and Windows.
- **Studio Presenter Console (`S`):** Dual-window live sync with current/next slide previews, **horizontal thumbnail filmstrip** to jump out of sequence without flashing the audience screen, countdown pacing bar (`5–30 min`), `A-/A+` notes zoom, one-click Blackout, and instant `EN / 中文` UI toggle.
- **Edit right before going on stage (`E`):** Click any dashed text to edit, drop a draggable **floating Call-out box** (`+ Callout` — ideal for venue Wi-Fi passwords, Slido codes, or announcements), click any image to swap it, edit speaker notes live, and press `⌘S / Ctrl+S` to save a clean copy with zero runtime residue. Sync edits back to `slides/*.html` anytime with `sync_edits.py`.
- **Live-stage navigation:** Spotlight slide search (`/` or `⌘K`), subtle laser pointer (`L`), grouped thumbnail overview (`G`) with hide/show (`H`) and drag-to-reorder, progressive reveal (`data-step`), and `?wm=Confidential` live screen watermarks.
- **Automated visual QA for AI agents:** `check_deck.py` renders every slide in headless Chromium and flags text overflow, clipping, safe-margin violations, missing font glyphs, external links, uneditable text blocks, and copy-rule issues—outputting `report.md` and `overview.png` so the agent fixes layout bugs before delivery.

---

## Install as an AI-Agent Skill

Clone into your agent's skills directory:

```bash
# Claude Code (global)
git clone https://github.com/MurrayCMY/html-deck.git ~/.claude/skills/html-deck

# Antigravity (global)
git clone https://github.com/MurrayCMY/html-deck.git ~/.gemini/antigravity/skills/html-deck

# Or clone anywhere for Cursor / Codex / OpenCode and point to SKILL.md
git clone https://github.com/MurrayCMY/html-deck.git
```

Install Python dependencies (Python 3.9+):

```bash
cd html-deck
pip install -r requirements.txt
# Optional if Chrome/Edge is already installed:
python -m playwright install chromium
# Download Noto Sans SC (SIL OFL 1.1) for CJK font subsetting:
python scripts/subset_fonts.py --download
```

Then ask your agent: *"Make a 12-slide investor deck for..."*, *"Convert this PPTX into an HTML deck"*, or *"Export a watermarked readonly PDF for Partner X."*

---

## Quick Start (CLI)

```bash
# 1) Scaffold a new deck (themes: forest | navy | mono; lang: zh | en)
python scripts/new_deck.py my-pitch --title "Acme · Seed Deck" --theme navy --lang en

# 2) Build a single self-contained HTML file -> my-pitch/dist/my-pitch-v1.html
python scripts/build_deck.py my-pitch

# 3) Run automated QA -> my-pitch/dist/my-pitch-v1-check/report.md + overview.png
python scripts/check_deck.py my-pitch/dist/my-pitch-v1.html

# 4) Export watermarked PDF, high-res PNGs, or speaker-notes pitch script
python scripts/export_pdf.py my-pitch/dist/my-pitch-v1.html --watermark "Confidential · 2026-11-28"
python scripts/export_pdf.py my-pitch/dist/my-pitch-v1.html --png --pages 1,3,A1 --scale 2
python scripts/export_notes.py my-pitch/dist/my-pitch-v1.html

# 5) Sync in-browser edits (E -> Ctrl/Cmd+S) back into slides/*.html
python scripts/sync_edits.py my-pitch/dist/my-pitch-v1-edited-1128-1400.html my-pitch
python scripts/build_deck.py my-pitch --bump

# 6) Convert an existing PowerPoint file to an editable HTML deck
python scripts/pptx_to_html.py existing.pptx -o existing-deck
```

---

## Using in Other AIs (ChatGPT, Grok, Gemini Web)

If you use a web chat interface without a local skill runner:

1. Upload `references/slide-contract.md` and `references/authoring-guide.md` (or paste their contents).
2. Ask the model to output only `<section class="s" data-t="..." data-g="...">` slide fragments (no `<html>`, `<head>`, or `<script>`).
3. Save the output to `my-deck/slides/01-slides.html` and run `python scripts/build_deck.py my-deck`.

---

## Keyboard Shortcuts (Inside Any Built Deck)

| Key | Action |
|---|---|
| `→` / `Space` / `←` | Next / previous slide (or next `data-step` reveal) |
| `/` or `⌘K` / `Ctrl+K` | Spotlight slide search by title, chapter, or number |
| `G` | Grouped thumbnail overview (`H` hide/show, drag to reorder) |
| `L` | Toggle subtle laser pointer (`Esc` to turn off) |
| `E` | Edit mode (edit text, click **+ Callout** for Wi-Fi/event cards, click image to swap, edit Notes, `⌘S / Ctrl+S` save copy) |
| `S` | Studio Presenter Console (thumbnail jump strip, countdown pacing bar, `A-/A+` notes zoom, blackout toggle, `EN / 中文` toggle) |
| `P` | Export PDF dialog (custom watermark, appendix/hidden toggles) |
| `F` | Fullscreen |
| `B` / `.` | Black screen (any key to resume) |
| `12` + `Enter` / `A1` + `Enter` | Jump directly to slide 12 or appendix A1 |
| `?` | Show shortcuts |

URL parameters: `?wm=Watermark+Text` (temporary screen watermark), `?readonly` (hide edit controls), `?lang=en` / `?lang=zh` (override UI language), `?present` (force presentation mode on mobile).

---

## Examples Included

- **Chinese Pitch Deck (`forest` theme, 16 slides):** [`examples/demo-deck/dist/demo-deck-v1.html`](examples/demo-deck/dist/demo-deck-v1.html)
- **English Visual Showcase Deck (`navy` theme, 8 slides):** [`examples/sample-en-deck/dist/sample-en-deck-v3.html`](examples/sample-en-deck/dist/sample-en-deck-v3.html) — showcases full-bleed photography with scrim, 24h SVG comparison curves, dark product UI mockup, vertical growth chart, SVG donut chart, and exported speaker notes.

---

## Project Structure

```text
html-deck/
├── SKILL.md                  # Agent skill entry point
├── requirements.txt          # Python dependencies
├── scripts/
│   ├── new_deck.py           # Scaffold a new deck folder
│   ├── build_deck.py         # Assemble single-file HTML + subset fonts + embed images
│   ├── check_deck.py         # Headless Chromium visual/layout/glyph/copy QA
│   ├── export_pdf.py         # Headless PDF & PNG exporter
│   ├── export_notes.py       # Export speaker notes to Markdown / Word (.docx)
│   ├── sync_edits.py         # Sync browser-edited HTML back to slides/*.html
│   ├── pptx_to_html.py       # PowerPoint (.pptx) -> editable HTML deck
│   └── subset_fonts.py       # Noto Sans SC WOFF2 subsetting
├── templates/
│   ├── shell.html            # Presentation runtime shell (zh/en, v2.0)
│   ├── components.css        # Grids, cards, metrics, tables, bars, vbars, compare, flow, quad, timeline, mockup, callout
│   ├── theme.css             # Default forest theme
│   └── themes/               # navy.css, mono.css
├── references/               # slide-contract.md, authoring-guide.md, pitfalls.md, check-rules.example.json
├── examples/                 # demo-deck (zh) & sample-en-deck (en)
└── tests/acceptance.py       # 99-check end-to-end Playwright acceptance suite
```

## Testing

```bash
python tests/acceptance.py          # Full suite (99 checks)
python tests/acceptance.py 1 2 3 13 # Selected test groups
```

## License

MIT License — see [LICENSE](LICENSE). Noto Sans SC is licensed under SIL OFL 1.1.
