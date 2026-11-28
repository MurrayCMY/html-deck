"""Export speaker notes (<aside class="notes">) from an HTML deck into a Markdown or Word (.docx) pitch script.

  python export_notes.py dist/demo-deck-v1.html                   # -> demo-deck-v1-notes.md
  python export_notes.py examples/demo-deck/ -o script.md         # directly from source folder
  python export_notes.py dist/demo-deck-v1.html -o script.docx    # Word format (requires python-docx)
  python export_notes.py deck.html --hidden --no-appendix
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from lxml import html as lhtml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _deck import read, write  # noqa: E402


def load_sections(src: Path) -> tuple[str, list[dict]]:
    if src.is_dir():
        meta = json.loads(read(src / 'deck.json')) if (src / 'deck.json').is_file() else {}
        title = meta.get('title') or src.name
        sdir = src / meta.get('slides', 'slides')
        raw = '\n'.join(read(f) for f in sorted(sdir.glob('*.html')))
    else:
        raw = read(src)
        cm = re.search(r'<script[^>]*id=["\']dk-config["\'][^>]*>(.*?)</script>', raw, re.S | re.I)
        cfg = json.loads(cm.group(1)) if cm else {}
        tm = re.search(r'<title>(.*?)</title>', raw, re.S | re.I)
        title = cfg.get('title') or (tm.group(1).strip() if tm else src.stem)

    doc = lhtml.fromstring(f'<div id="_root">{raw}</div>')
    secs = [s for s in doc.xpath('.//section') if 's' in (s.get('class') or '').split()]

    first_app = next((k for k, s in enumerate(secs) if s.get('data-appendix') is not None), len(secs))
    m_cnt = a_cnt = 0
    slides = []
    for k, s in enumerate(secs):
        is_hid = s.get('data-hidden') is not None
        is_app = k >= first_app
        if is_hid:
            label = f'H{k + 1}'
        elif is_app:
            a_cnt += 1
            label = f'A{a_cnt}'
        else:
            m_cnt += 1
            label = f'{m_cnt:02d}'

        notes_el = s.xpath('.//aside[contains(concat(" ", normalize-space(@class), " "), " notes ")]')
        paras: list[str] = []
        if notes_el:
            ps = notes_el[0].xpath('.//p')
            if ps:
                paras = [' '.join(p.text_content().split()) for p in ps if p.text_content().strip()]
            else:
                txt = ' '.join(notes_el[0].text_content().split())
                if txt:
                    paras = [txt]

        slides.append({
            'label': label,
            'title': (s.get('data-t') or '').strip() or f'Slide {k + 1}',
            'group': (s.get('data-g') or '').strip() or ('附录' if is_app else '正文'),
            'hidden': is_hid,
            'appendix': is_app,
            'notes': paras,
        })
    return title, slides


def to_markdown(title: str, slides: list[dict]) -> str:
    total_chars = sum(len(p) for s in slides for p in s['notes'])
    est_min = max(1, round(total_chars / 220)) if total_chars else 0
    lines = [
        f'# {title} — 演讲逐字稿 / Speaker Notes',
        '',
        f'- 页数：{len(slides)} 页 · 有备注 {sum(1 for s in slides if s["notes"])} 页'
        + (f' · 约 {total_chars} 字（预计 {est_min} 分钟）' if total_chars else ''),
        '',
    ]
    last_group = None
    for s in slides:
        if s['group'] != last_group:
            lines += [f'## {s["group"]}', '']
            last_group = s['group']
        tag = '（隐藏页）' if s['hidden'] else ''
        lines += [f'### {s["label"]} · {s["title"]}{tag}', '']
        if s['notes']:
            for p in s['notes']:
                lines += [p, '']
        else:
            lines += ['> *（本页无演讲备注）*', '']
    return '\n'.join(lines)


def to_docx(title: str, slides: list[dict], out: Path) -> None:
    try:
        import docx
    except ImportError:
        raise SystemExit('导出 .docx 需要 python-docx：请先运行 `pip install python-docx`。')
    doc = docx.Document()
    doc.add_heading(f'{title} — Speaker Notes', level=0)
    last_group = None
    for s in slides:
        if s['group'] != last_group:
            doc.add_heading(s['group'], level=1)
            last_group = s['group']
        tag = ' (Hidden)' if s['hidden'] else ''
        doc.add_heading(f'{s["label"]} · {s["title"]}{tag}', level=2)
        if s['notes']:
            for p in s['notes']:
                doc.add_paragraph(p)
        else:
            doc.add_paragraph('(No speaker notes)')
    out.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('src', help='Built deck .html or source deck folder')
    ap.add_argument('-o', '--out', help='Output .md or .docx path (default: <name>-notes.md)')
    ap.add_argument('--docx', action='store_true', help='Export as Word .docx instead of Markdown')
    ap.add_argument('--hidden', action='store_true', help='Include hidden slides')
    ap.add_argument('--no-appendix', action='store_true', help='Exclude appendix slides')
    a = ap.parse_args()

    src = Path(a.src).resolve()
    title, slides = load_sections(src)
    slides = [s for s in slides if (a.hidden or not s['hidden']) and (not a.no_appendix or not s['appendix'])]

    want_docx = a.docx or (a.out and Path(a.out).suffix.lower() == '.docx')
    if a.out:
        out = Path(a.out).resolve()
    else:
        stem = src.name if src.is_dir() else src.stem
        out = (src / f'{stem}-notes' if src.is_dir() else src.with_name(f'{stem}-notes')).with_suffix('.docx' if want_docx else '.md')

    if want_docx:
        to_docx(title, slides, out)
    else:
        write(out, to_markdown(title, slides))
    print(f'✓ {out}（{len(slides)} 页，{sum(1 for s in slides if s["notes"])} 页含备注）')


if __name__ == '__main__':
    main()
