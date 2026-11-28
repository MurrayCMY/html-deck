<p align="center">
  <img src="docs/images/banner.svg" alt="html-deck: single-file offline HTML presentations built for AI agents" width="100%">
</p>

<p align="center">
  <b>The AI-agent skill for single-file, offline HTML presentations.</b><br>
  One portable <code>.html</code> file that presents on stage, edits live in the browser, and exports to watermarked PDF.
</p>

<p align="center">
  <a href="https://github.com/MurrayCMY/html-deck/actions/workflows/test.yml"><img alt="CI" src="https://img.shields.io/github/actions/workflow/status/MurrayCMY/html-deck/test.yml?branch=main&style=flat-square&label=CI&labelColor=141413"></a>
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-2f2e2b?style=flat-square&labelColor=141413"></a>
  <img alt="Python 3.9+" src="https://img.shields.io/badge/python-3.9%2B-2f2e2b?style=flat-square&labelColor=141413">
  <img alt="English and Chinese" src="https://img.shields.io/badge/lang-EN%20%7C%20%E7%AE%80%E4%BD%93%E4%B8%AD%E6%96%87-2f2e2b?style=flat-square&labelColor=141413">
  <img alt="Offline single-file" src="https://img.shields.io/badge/format-single--file%20HTML-2f2e2b?style=flat-square&labelColor=141413">
</p>

<p align="center">
  <a href="#product-tour">Product tour</a> &nbsp;·&nbsp;
  <a href="#features">Features</a> &nbsp;·&nbsp;
  <a href="#quick-start">Quick start</a> &nbsp;·&nbsp;
  <a href="#let-an-ai-agent-do-it">AI agents</a> &nbsp;·&nbsp;
  <a href="#shortcuts">Shortcuts</a> &nbsp;·&nbsp;
  <a href="README_zh.md">简体中文</a>
</p>

<br>

<p align="center">
  <img src="docs/images/en/hero.png" alt="html-deck visual-first slide example" width="100%">
  <br>
  <sub><b>Visual-first single-file slides</b> — crisp vector charts, product UI mockups, photography, and embedded fonts in one offline <code>.html</code> file.</sub>
</p>

---

## Why html-deck

AI agents are great at structuring stories and writing clean HTML/CSS—and terrible at fighting PowerPoint XML or broken cloud slide templates. Meanwhile, founders still need a deck that works reliably offline in a boardroom, lets them fix a typo or drop a venue Wi-Fi notice 2 minutes before going on stage, and exports cleanly to watermarked PDF.

`html-deck` splits the job cleanly: **the AI agent writes semantic `<section class="s">` slide content; the skill handles everything required to present, edit, QA, and distribute.**

| | PowerPoint / Google Slides | **html-deck** |
|---|---|---|
| **AI authoring** | Fragile XML or generic templates | **Clean semantic HTML + restrained CSS design system** |
| **Visual QA** | Manual eyeball check | **Automated headless Chromium check** (overflow, glyphs, copy, screenshots) |
| **Viewing & offline** | Needs app, fonts drift across OS | **One offline `.html`**, embedded WebP images & WOFF2 font subset |
| **Live stage edits** | Re-export and re-upload | **Press `E` in browser** to edit text, notes, images, or add call-outs |

---

## Product tour

<table>
  <tr>
    <td width="50%" valign="top">
      <img src="docs/images/en/presenter.png" alt="Studio Presenter Console" width="100%">
      <br>
      <sub><b>Studio Presenter Console (<code>S</code>)</b> — current &amp; next slide, countdown pacing bar, <code>A-/A+</code> notes zoom, blackout toggle, <code>EN / 中文</code> switch, and bottom thumbnail strip for out-of-sequence jumps.</sub>
    </td>
    <td width="50%" valign="top">
      <img src="docs/images/en/edit-callout.png" alt="In-browser edit mode and floating callout box" width="100%">
      <br>
      <sub><b>Live Edit Mode &amp; Floating Call-out (<code>E</code>)</b> — frosted Studio Edit Bar, inline text editing, click-to-swap images, speaker notes drawer, and draggable <code>+ Callout</code> cards (e.g. venue Wi-Fi password) in Glass / Light / Accent styles.</sub>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <img src="docs/images/en/overview.png" alt="Grouped slide overview" width="100%">
      <br>
      <sub><b>Grouped Overview (<code>G</code>)</b> — slides organized by chapter; press <code>H</code> to hide/show backup slides and drag thumbnails to reorder right before a pitch.</sub>
    </td>
    <td width="50%" valign="top">
      <img src="docs/images/en/search.png" alt="Spotlight slide search" width="100%">
      <br>
      <sub><b>Spotlight Slide Search (<code>/</code> or <code>⌘K</code>)</b> — jump to any slide or appendix by title, chapter, or number during live Q&amp;A.</sub>
    </td>
  </tr>
</table>

---

## Features

<table>
  <tr>
    <td width="33%" valign="top">
      <h4>Studio Presenter Console</h4>
      Dual-window live sync with countdown pacing bar (<code>5–30 min</code>), step-reveal dots, <code>A-/A+</code> notes zoom, blackout button, and bottom thumbnail jump strip.
    </td>
    <td width="33%" valign="top">
      <h4>In-browser edit &amp; call-outs</h4>
      Press <code>E</code> to edit text, swap images, edit speaker notes, or drop a draggable <code>+ Callout</code> box (Wi-Fi, Slido, announcements), then <code>⌘S</code> to save a clean copy.
    </td>
    <td width="33%" valign="top">
      <h4>Round-trip source sync</h4>
      <code>sync_edits.py</code> writes browser-saved edits cleanly back into <code>slides/*.html</code> while preserving <code>%%VERSION%%</code> tokens for future builds.
    </td>
  </tr>
  <tr>
    <td valign="top">
      <h4>Automated Chromium QA</h4>
      <code>check_deck.py</code> flags text overflow, clipping, safe margins, missing font glyphs, external links, uneditable text blocks, and copy rules—with per-slide PNGs and <code>overview.png</code>.
    </td>
    <td valign="top">
      <h4>Watermarked PDF &amp; PNG export</h4>
      Export <code>1920×1080</code> PDFs or 2× PNGs via browser (<code>P</code>) or CLI, with custom watermarks, appendix/hidden toggles, readonly builds, and <code>?wm=</code> URL watermarks.
    </td>
    <td valign="top">
      <h4>PPTX import &amp; pitch scripts</h4>
      Convert existing <code>.pptx</code> decks into editable HTML with <code>pptx_to_html.py</code>, and export speaker notes to Markdown or Word (<code>.docx</code>) with <code>export_notes.py</code>.
    </td>
  </tr>
  <tr>
    <td valign="top">
      <h4>Self-contained offline builds</h4>
      Images auto-compress to WebP and embed as base64; CJK/Latin fonts subset to WOFF2 automatically. Never overwrites prior versions (<code>--bump</code>).
    </td>
    <td valign="top">
      <h4>Live-stage navigation</h4>
      Spotlight search (<code>/</code> / <code>⌘K</code>), laser pointer (<code>L</code>), progressive reveal (<code>data-step</code>), black screen (<code>B</code>), and automatic portrait reading mode on mobile.
    </td>
    <td valign="top">
      <h4>English &amp; 简体中文</h4>
      Full bilingual shell UI, Presenter Console instant <code>EN / 中文</code> switch, language-aware copy rules, and 3 built-in themes (<code>forest</code>, <code>navy</code>, <code>mono</code>).
    </td>
  </tr>
</table>

---

## Let an AI agent do it

`html-deck` is built for coding agents: **Claude Code, Antigravity, Cursor, Codex, OpenCode**…

```bash
# Claude Code (global)
git clone https://github.com/MurrayCMY/html-deck.git ~/.claude/skills/html-deck

# Antigravity (global)
git clone https://github.com/MurrayCMY/html-deck.git ~/.gemini/antigravity/skills/html-deck
```

Install dependencies once (Python 3.9+):

```bash
pip install -r requirements.txt
python -m playwright install chromium          # optional if Chrome / Edge is installed
python scripts/subset_fonts.py --download      # Noto Sans SC (SIL OFL 1.1) for CJK
```

Then just ask your agent:

```text
Using html-deck, create a 12-slide investor pitch deck in English (navy theme) for [your company].
Start by proposing the slide-by-slide storyline. Once I approve, build the deck, run check_deck.py
until there are 0 errors, and export a watermarked PDF.
```

<details>
<summary><b>Using in ChatGPT, Grok, or Gemini Web (no local skill runner)</b></summary>

1. Upload `references/slide-contract.md` and `references/authoring-guide.md` (or paste their contents).
2. Ask the model to output only `<section class="s" data-t="..." data-g="...">` slide fragments (no `<html>`, `<head>`, or `<script>`).
3. Save the output to `my-deck/slides/01-slides.html` and run `python scripts/build_deck.py my-deck`.
</details>

---

## Quick start

```bash
# 1) Scaffold a new deck (themes: forest | navy | mono; lang: zh | en)
python scripts/new_deck.py my-pitch --title "Acme · Seed Deck" --theme navy --lang en

# 2) Build a single self-contained HTML file -> my-pitch/dist/my-pitch-v1.html
python scripts/build_deck.py my-pitch

# 3) Run automated QA -> my-pitch/dist/my-pitch-v1-check/report.md + overview.png
python scripts/check_deck.py my-pitch/dist/my-pitch-v1.html

# 4) Export watermarked PDF, PNGs, or Markdown/Word pitch script
python scripts/export_pdf.py my-pitch/dist/my-pitch-v1.html --watermark "Confidential · 2026-11-28"
python scripts/export_notes.py my-pitch/dist/my-pitch-v1.html

# 5) Sync browser edits (E -> Cmd/Ctrl+S) back into slides/*.html and bump version
python scripts/sync_edits.py my-pitch/dist/my-pitch-v1-edited-1128-1400.html my-pitch
python scripts/build_deck.py my-pitch --bump
```

---

## How it works

```mermaid
%%{init: {'theme': 'base', 'themeVariables': { 'primaryColor': '#F6F5F1', 'primaryTextColor': '#141413', 'primaryBorderColor': '#D8D6CE', 'lineColor': '#6E6B63', 'secondaryColor': '#EFEEE8', 'tertiaryColor': '#FFFFFF' }}}%%
flowchart LR
    A["AI agent writes<br/>slides/*.html + assets/"] --> B["build_deck.py<br/>wraps shell, WebP &amp; WOFF2"]
    B --> C["check_deck.py<br/>Chromium overflow, glyph &amp; copy QA"]
    C --> D["One offline .html<br/>present, search, laser, Presenter View"]
    D --> E["Edit live (E) + Callouts<br/>Ctrl/Cmd+S clean copy"]
    E --> F["sync_edits.py<br/>round-trip back to slides/"]
    D --> G["export_pdf.py / export_notes.py<br/>watermarked PDF, PNG &amp; script"]
```

---

## Shortcuts

| Key | Action |
|---|---|
| `→` / `Space` / `←` | Next / previous slide (or next `data-step` reveal) |
| `/` or `⌘K` / `Ctrl+K` | Spotlight slide search by title, chapter, or number |
| `G` | Grouped thumbnail overview (`H` hide/show, drag to reorder) |
| `L` | Toggle laser pointer (`Esc` to turn off) |
| `E` | Edit mode (inline text, `+ Callout`, click image to swap, Notes, `⌘S / Ctrl+S` save) |
| `S` | Studio Presenter Console (thumbnail jump strip, countdown bar, `A-/A+` notes, blackout, `EN/中文`) |
| `P` | Export PDF dialog (watermark, appendix & hidden toggles) |
| `F` / `B` / `?` | Fullscreen / Black screen / Shortcuts help |
| `12` + `Enter` / `A1` + `Enter` | Jump directly to slide 12 or appendix A1 |

URL parameters: `?wm=Watermark` · `?readonly` · `?lang=en|zh` · `?present` (force presentation mode on mobile).

---

## Examples & testing

- **English showcase deck (`navy`, 8 slides):** [`examples/sample-en-deck/dist/sample-en-deck-v3.html`](examples/sample-en-deck/dist/sample-en-deck-v3.html)
- **Chinese pitch deck (`forest`, 16 slides):** [`examples/demo-deck/dist/demo-deck-v1.html`](examples/demo-deck/dist/demo-deck-v1.html)
- **Automated acceptance suite (99 Playwright checks):** `python tests/acceptance.py`

## License

[MIT License](LICENSE). Noto Sans SC (downloaded on demand by `subset_fonts.py`) is licensed under SIL OFL 1.1.

<br>

<p align="center"><sub>Built for founders and presenters who want AI speed without sacrificing stage-ready craft.</sub></p>
