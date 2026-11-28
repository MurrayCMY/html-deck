"""Sync in-browser edits (saved via E -> Ctrl/Cmd+S) back into a deck's slides/*.html source folder.

  python sync_edits.py dist/demo-deck-v1-编辑于1126-1430.html examples/demo-deck/
  python sync_edits.py edited.html my-deck/ --dry-run

How it works: build_deck.py writes `<!-- 01-opening.html -->` markers before each source file inside
#dk-deck. This script splits the edited HTML by those markers, cleans any leftover runtime attributes,
restores %%VERSION%% / %%DATE%% tokens inside footers, and updates slides/*.html.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _deck import read, write  # noqa: E402

MARKER_RE = re.compile(r'<!--\s*([^\s<>]+\.html)\s*-->')


def clean_html(fragment: str) -> str:
    fragment = re.sub(r'\s+contenteditable="[^"]*"', '', fragment)
    fragment = re.sub(r'\s+spellcheck="[^"]*"', '', fragment)
    return fragment.strip() + '\n'


def restore_tokens(html: str, cfg: dict) -> str:
    ver = cfg.get('version')
    date = cfg.get('date')

    def fix_foot(m):
        block = m.group(0)
        if ver:
            block = block.replace(ver, '%%VERSION%%')
        if date:
            block = block.replace(date, '%%DATE%%')
        return block

    return re.sub(r'<div\b[^>]*class="[^"]*\bfoot\b[^"]*"[^>]*>.*?</div>', fix_foot, html, flags=re.S | re.I)


def extract_deck_body(text: str) -> tuple[str, dict]:
    cfg = {}
    cm = re.search(r'<script[^>]*id=["\']dk-config["\'][^>]*>(.*?)</script>', text, re.S | re.I)
    if cm:
        try:
            cfg = json.loads(cm.group(1))
        except json.JSONDecodeError:
            pass
    dm = re.search(r'<div\s+id=["\']dk-deck["\']>(.*)</div>\s*<script[^>]*id=["\']dk-config', text, re.S | re.I)
    if not dm:
        raise SystemExit('找不到 <div id="dk-deck">，请确认输入是由 html-deck 构建或另存的文件。')
    return dm.group(1), cfg


def sync(edited_path: Path, deck_dir: Path, dry_run: bool = False) -> tuple[int, int]:
    meta_path = deck_dir / 'deck.json'
    meta = json.loads(read(meta_path)) if meta_path.is_file() else {}
    sdir = deck_dir / meta.get('slides', 'slides')
    if not sdir.is_dir():
        raise SystemExit(f'找不到幻灯片源目录：{sdir}')

    body, cfg = extract_deck_body(read(edited_path))
    markers = list(MARKER_RE.finditer(body))
    if not markers:
        raise SystemExit('编辑后的文件缺少源文件标记（<!-- xxx.html -->），无法自动拆分回 slides/。')

    # If user reordered slides before the first marker, warn and include them in the first chunk.
    prefix = body[:markers[0].start()].strip()
    updated = unchanged = 0
    for idx, m in enumerate(markers):
        fname = m.group(1)
        start = m.end()
        end = markers[idx + 1].start() if idx + 1 < len(markers) else len(body)
        chunk = body[start:end].strip()
        if idx == 0 and prefix:
            chunk = prefix + '\n' + chunk
        chunk = restore_tokens(clean_html(chunk), cfg)
        target = sdir / fname
        old = read(target) if target.is_file() else None
        if old is not None and old.replace('\r\n', '\n').strip() == chunk.strip():
            unchanged += 1
            continue
        updated += 1
        status = '[dry-run] 将更新' if dry_run else '已更新'
        print(f'  {status}: {target.relative_to(deck_dir)}')
        if not dry_run:
            write(target, chunk)

    return updated, unchanged


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('edited', help='HTML file saved from browser edit mode (E -> Ctrl/Cmd+S)')
    ap.add_argument('deck_dir', help='Source deck folder containing deck.json and slides/')
    ap.add_argument('--dry-run', action='store_true', help='Preview which slide files would change without writing')
    a = ap.parse_args()

    upd, same = sync(Path(a.edited).resolve(), Path(a.deck_dir).resolve(), dry_run=a.dry_run)
    action = '预计更新' if a.dry_run else '已同步'
    print(f'✓ {action} {upd} 个文件，{same} 个文件无变化。')
    if upd and not a.dry_run:
        print('  下一步：运行 build_deck.py <目录> --bump 重新构建（更新字体子集与版本号）。')


if __name__ == '__main__':
    main()
