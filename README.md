# html-deck

[中文说明 (README_zh.md)](README_zh.md)

**One offline `.html` file that presents, edits, and exports to watermarked PDF—built as an AI-agent skill.**

![html-deck demo](docs/demo.gif)

An AI agent writes clean `<section class="s">` slide fragments using a restrained CSS component library. `html-deck` handles everything else: presentation shell, font subsetting, base64 image embedding, automated layout/overflow QA, in-browser editing, presenter view, PPTX import, and watermarked PDF export.

---

## Why Single-File HTML Decks?

- **Zero dependencies to view:** Double-click one `.html` file in Chrome, Safari, Edge, or mobile WeChat—completely offline, consistent fonts across macOS and Windows.
- **Built for real pitching:** Keyboard/trackpad navigation, grouped thumbnail overview (`G`), hide/unhide backup slides (`H`), drag-to-reorder slides, dual-window Presenter View (`S`) with speaker notes and timer, black screen (`B`), and `?wm=Confidential` live watermarks.
- **Edit right before the meeting:** Press `E` in the browser to edit slide text or speaker notes, then `⌘S / Ctrl+S` to save a clean copy (with zero runtime residue). Sync edits back to your `slides/*.html` source with `sync_edits.py`.
- **Automated visual QA for AI agents:** `check_deck.py` renders every slide in headless Chromium and flags text overflow, clipping, safe-margin violations, missing font glyphs, external links, uneditable text blocks, and copy-rule issues—outputting `report.md` and `overview.png` so the agent fixes bugs before handing you the deck.

---

## Quick Start

### 1. Install Dependencies

Requires Python 3.9+ and either Playwright's Chromium or a local Chrome / Edge installation.

```bash
pip install -r requirements.txt
# Optional if Chrome/Edge is already installed:
python -m playwright install chromium
# Download Noto Sans SC (SIL OFL 1.1) for CJK font subsetting:
python scripts/subset_fonts.py --download
```

### 2. Create, Build, Check, Export

```bash
# 1) Scaffold a new deck (themes: forest | navy | mono; lang: zh | en)
python scripts/new_deck.py my-pitch --title "Acme · Seed Deck" --theme navy --lang en

# 2) Build a single self-contained HTML file -> my-pitch/dist/my-pitch-v1.html
python scripts/build_deck.py my-pitch

# 3) Run automated QA -> my-pitch/dist/my-pitch-v1-check/report.md + overview.png
python scripts/check_deck.py my-pitch/dist/my-pitch-v1.html

# 4) Export watermarked PDF or high-res PNGs
python scripts/export_pdf.py my-pitch/dist/my-pitch-v1.html --watermark "Confidential · 2026-11-28"
python scripts/export_pdf.py my-pitch/dist/my-pitch-v1.html --png --pages 1,3,A1 --scale 2

# 5) Export speaker notes as a Markdown (or --docx) pitch script
python scripts/export_notes.py my-pitch/dist/my-pitch-v1.html
```

### 3. Round-Trip Browser Edits & PPTX Import

```bash
# Sync in-browser edits (E -> Ctrl/Cmd+S) back into slides/*.html
python scripts/sync_edits.py my-pitch/dist/my-pitch-v1-edited-1128-1400.html my-pitch
python scripts/build_deck.py my-pitch --bump

# Convert an existing PowerPoint file to an editable HTML deck
python scripts/pptx_to_html.py existing.pptx -o existing-deck
```

---

## Installing as an AI-Agent Skill

Copy or symlink this repository into your agent's skills directory:

- **Claude Code:** `~/.claude/skills/html-deck` (or `.claude/skills/html-deck` in a repo)
- **Antigravity:** `~/.gemini/antigravity/skills/html-deck`
- **Cursor / Codex / OpenCode:** Point your rules or skills directory to `SKILL.md`

Then just ask your agent: *"Make a 12-slide investor deck for..."*, *"Convert this PPTX into an HTML deck"*, or *"Export a watermarked readonly PDF for Partner X."*

---

## Using in Other AIs (ChatGPT, Grok, Gemini Web)

If you use a chat interface without a local skill runner:

1. Upload `references/slide-contract.md` and `references/authoring-guide.md` (or paste their contents).
2. Ask the model to output only `<section class="s" data-t="..." data-g="...">` slide fragments (no `<html>`, `<head>`, or `<script>`).
3. Save the output to `my-deck/slides/01-slides.html` and run `python scripts/build_deck.py my-deck`.

---

## Keyboard Shortcuts (Inside Any Built Deck)

| Key | Action |
|---|---|
| `→` / `Space` / `←` | Next / previous slide (or next `data-step` reveal) |
| `/` or `⌘K` / `Ctrl+K` | Quick slide search by title, chapter, or number |
| `G` | Grouped thumbnail overview (`H` hide/show, drag to reorder) |
| `L` | Toggle subtle laser pointer (`Esc` to turn off) |
| `E` | Edit mode (edit text, click **+ Callout** for Wi-Fi/event cards, click image to swap, edit Notes, `⌘S / Ctrl+S` save copy) |
| `S` | Studio Presenter Console (countdown pacing bar, `A-/A+` notes zoom, blackout toggle, next slide) |
| `P` | Export PDF dialog (custom watermark, appendix/hidden toggles) |
| `F` | Fullscreen |
| `B` / `.` | Black screen (any key to resume) |
| `12` + `Enter` / `A1` + `Enter` | Jump directly to slide 12 or appendix A1 |
| `?` | Show shortcuts |

URL parameters: `?wm=Watermark+Text` (temporary screen watermark), `?readonly` (hide edit controls), `?lang=en` / `?lang=zh` (override UI language), `?present` (force presentation mode on mobile).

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
│   ├── shell.html            # Presentation runtime shell (zh/en)
│   ├── components.css        # Grids, cards, metrics, tables, bars, vbars, compare, flow, quad, timeline
│   ├── theme.css             # Default forest theme
│   └── themes/               # navy.css, mono.css
├── references/               # slide-contract.md, authoring-guide.md, pitfalls.md, check-rules.example.json
├── examples/demo-deck/       # Complete 16-slide fictional demo deck
└── tests/acceptance.py       # End-to-end Playwright acceptance suite
```

## Testing

```bash
python tests/acceptance.py          # Full suite
python tests/acceptance.py 1 2 3 8  # Selected test groups
```

## License

MIT License — see [LICENSE](LICENSE). Noto Sans SC is licensed under SIL OFL 1.1.
