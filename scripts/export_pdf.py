"""Export a deck to PDF (one 1920×1080 page per slide) or to PNG images, headless.
Uses the deck's own print routine, so the result matches the in-browser “导出 PDF” button.

  python export_pdf.py deck.html                              # -> deck.pdf (visible slides incl. appendix)
  python export_pdf.py deck.html --watermark "仅供评估 · 2026-11-26" --no-appendix -o out.pdf
  python export_pdf.py deck.html --hidden                     # include hidden slides
  python export_pdf.py deck.html --png --pages 3,7,A1 --scale 2   # -> deck-png/03.png ...
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _deck import launch_browser, open_deck, parse_pages  # noqa: E402


def pdf_pages(path: Path) -> int:
    data = path.read_bytes()
    return len(re.findall(rb'/Type\s*/Page(?![s\w])', data))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('deck')
    ap.add_argument('-o', '--out')
    ap.add_argument('--watermark', help='watermark text (default: the deck’s own ?wm / build watermark)')
    ap.add_argument('--no-appendix', action='store_true')
    ap.add_argument('--hidden', action='store_true', help='include hidden slides')
    ap.add_argument('--png', action='store_true', help='export PNG images instead of PDF')
    ap.add_argument('--pages', help='PNG only: e.g. 3,7,A1 or 2-5 (default: all visible)')
    ap.add_argument('--scale', type=float, default=1, help='PNG pixel ratio (2 = 3840×2160)')
    a = ap.parse_args()

    deck = Path(a.deck).resolve()
    opts = {'appendix': not a.no_appendix, 'hidden': a.hidden}
    if a.watermark is not None:
        opts['watermark'] = a.watermark

    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = launch_browser(p)
        page, errs = open_deck(b, deck, scale=a.scale if a.png else 1)
        if a.png:
            out = Path(a.out) if a.out else deck.with_name(deck.stem + '-png')
            out.mkdir(parents=True, exist_ok=True)
            labels = page.evaluate('dk.labels()')
            idx = parse_pages(a.pages, labels)
            page.add_style_tag(content='*{animation:none!important;transition:none!important}')
            page.evaluate('o=>dk.preparePrint(o)', opts)
            page.evaluate("document.body.classList.add('dk-allsteps')")
            for k in idx:
                page.evaluate(f'dk.go({k})')
                page.wait_for_timeout(80)
                lab = labels[k] or f'hidden-{k + 1}'
                name = (f'{int(lab):02d}' if lab.isdigit() else lab) + '.png'
                page.screenshot(path=str(out / name))
                print('  ', out / name)
            print(f'✓ {len(idx)} 张图片 → {out}')
        else:
            out = Path(a.out) if a.out else deck.with_suffix('.pdf')
            n = page.evaluate('o=>dk.preparePrint(o)', opts)
            page.pdf(path=str(out), width='1920px', height='1080px', print_background=True,
                     prefer_css_page_size=True, margin={'top': '0', 'right': '0', 'bottom': '0', 'left': '0'})
            page.evaluate('dk.cleanupPrint()')
            got = pdf_pages(out)
            print(f'✓ {out}（{got} 页{"" if got == n else f"，预期 {n} 页"}）'
                  + (f" · 水印「{opts['watermark']}」" if opts.get('watermark') else ''))
        if errs:
            print('  ! 页面 JS 错误：', *errs, sep='\n    ')
        b.close()


if __name__ == '__main__':
    main()
