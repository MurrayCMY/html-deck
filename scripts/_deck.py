"""Shared helpers for html-deck scripts (paths, browser launch, small parsing utilities)."""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = ROOT / 'templates'

if hasattr(sys.stdout, 'reconfigure'):
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except Exception:
        pass

SECTION_RE = re.compile(r'<section\b[^>]*\bclass\s*=\s*["\'](?:[^"\']*\s)?s(?:\s[^"\']*)?["\'][^>]*>', re.I)


def read(p) -> str:
    return Path(p).read_text(encoding='utf-8')


def write(p, s: str) -> None:
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    Path(p).write_text(s, encoding='utf-8', newline='\n')


def file_url(p) -> str:
    return Path(p).resolve().as_uri()


def count_sections(html: str) -> int:
    return len(SECTION_RE.findall(html))


def launch_browser(p, headless: bool = True):
    """Launch Chromium via Playwright. Falls back to installed Chrome / Edge if the
    bundled browser is missing (so `playwright install chromium` is optional)."""
    errors = []
    for kw in ({}, {'channel': 'chrome'}, {'channel': 'msedge'}):
        try:
            return p.chromium.launch(headless=headless, **kw)
        except Exception as e:  # noqa: BLE001
            errors.append(f"{kw or 'bundled'}: {str(e).splitlines()[0]}")
    exe = os.environ.get('HTML_DECK_CHROME')
    if exe:
        return p.chromium.launch(headless=headless, executable_path=exe)
    raise SystemExit('找不到可用的 Chromium。请运行 `python -m playwright install chromium`，'
                     '或安装 Chrome / Edge，或设置 HTML_DECK_CHROME=浏览器路径。\n' + '\n'.join(errors))


def open_deck(browser, path, width=1920, height=1080, query='', scale=1):
    page = browser.new_page(viewport={'width': width, 'height': height}, device_scale_factor=scale)
    errs: list[str] = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.goto(file_url(path) + (('?' + query) if query else ''))
    page.wait_for_function('window.dk && document.fonts && document.fonts.status === "loaded"', timeout=30000)
    page.add_style_tag(content='#dk-ctrl,#dk-prog,#dk-toast{display:none!important}')
    return page, errs


def parse_pages(spec: str | None, labels: list) -> list[int]:
    """'3,7,A1,5-8' -> slide indexes, using the deck's visible labels ('1','2',...,'A1')."""
    if not spec:
        return [k for k, l in enumerate(labels) if l is not None]
    out = []
    for part in spec.split(','):
        part = part.strip().upper()
        if not part:
            continue
        if '-' in part and not part.startswith('A'):
            a, b = part.split('-', 1)
            for n in range(int(a), int(b) + 1):
                if str(n) in labels:
                    out.append(labels.index(str(n)))
        elif part in labels:
            out.append(labels.index(part))
        else:
            print(f'  ! 页码 {part} 不存在，已跳过', file=sys.stderr)
    return out
