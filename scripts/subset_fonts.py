"""Subset Noto Sans SC (思源黑体) to the characters a deck actually uses and emit @font-face CSS.

Usage:
  python subset_fonts.py deck.html -o fonts.css [--common] [--font PATH]
  python subset_fonts.py --text "要包含的文字" -o fonts.css
  python subset_fonts.py --download            # fetch Noto Sans SC (OFL) into ~/.cache/html-deck

Font lookup order: --font, $HTML_DECK_FONT, <skill>/fonts/, ~/.cache/html-deck/,
then common system locations (Windows / macOS / Linux). A variable font (wght axis)
is instanced at 400 and 700; a static pair (Regular + Bold, .ttf/.otf/.ttc) also works.
Subset AFTER the text is final; characters typed later in edit mode fall back to system fonts.
"""
from __future__ import annotations

import argparse
import base64
import html as htmlmod
import io
import os
import re
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _deck import ROOT, read, write  # noqa: E402

FAMILY = 'NS'
DOWNLOAD_URL = 'https://github.com/google/fonts/raw/main/ofl/notosanssc/NotoSansSC%5Bwght%5D.ttf'
CACHE = Path.home() / '.cache' / 'html-deck'

BASE_CHARS = (''.join(chr(c) for c in range(0x20, 0x7F)) +
              '，。、；：？！“”‘’（）《》〈〉【】「」『』—…·～￥％＋－×÷＝≈≤≥±°℃→←↑↓▲▼●○■□◆★✓✕　'
              '０１２３４５６７８９一二三四五六七八九十百千万亿元年月日季度第页附录章节')


def gb2312_level1() -> str:
    out = []
    for hi in range(0xB0, 0xD8):
        for lo in range(0xA1, 0xFF):
            try:
                out.append(bytes([hi, lo]).decode('gb2312'))
            except UnicodeDecodeError:
                pass
    return ''.join(out)


def chars_from_html(text: str) -> set[str]:
    text = re.sub(r'data:[\w/+.-]+;base64,[A-Za-z0-9+/=]+', '', text)
    return set(text) | set(htmlmod.unescape(text))


# ---------------------------------------------------------------- font lookup
def _candidates() -> list[Path]:
    home = Path.home()
    c = []
    if os.environ.get('HTML_DECK_FONT'):
        c.append(Path(os.environ['HTML_DECK_FONT']))
    for d in (ROOT / 'fonts', CACHE):
        if d.is_dir():
            c += sorted(d.glob('NotoSansSC*')) + sorted(d.glob('SourceHanSans*')) + sorted(d.glob('*.ttf')) + sorted(d.glob('*.otf'))
    win = Path(os.environ.get('WINDIR', 'C:/Windows')) / 'Fonts'
    local = Path(os.environ.get('LOCALAPPDATA', home / 'AppData/Local')) / 'Microsoft/Windows/Fonts'
    for d in (win, local, home / 'Library/Fonts', Path('/Library/Fonts'), home / '.local/share/fonts', home / '.fonts'):
        if d.is_dir():
            c += sorted(d.glob('NotoSansSC*')) + sorted(d.glob('NotoSansCJKsc*')) + sorted(d.glob('NotoSansCJK-*.ttc'))
    for p in ('/usr/share/fonts/opentype/noto', '/usr/share/fonts/noto-cjk', '/usr/share/fonts/google-noto-cjk'):
        d = Path(p)
        if d.is_dir():
            c += sorted(d.glob('NotoSansCJK*'))
    seen, out = set(), []
    for p in c:
        if p.is_file() and p not in seen:
            seen.add(p)
            out.append(p)
    return out


def _open(path: Path):
    from fontTools.ttLib import TTFont, TTCollection
    if path.suffix.lower() == '.ttc':
        coll = TTCollection(str(path))
        for n, f in enumerate(coll.fonts):
            name = f['name'].getDebugName(1) or ''
            if ' SC' in name or name.endswith('SC'):
                return TTFont(str(path), fontNumber=n)
        return TTFont(str(path), fontNumber=0)
    return TTFont(str(path))


def _is_variable(font) -> bool:
    return 'fvar' in font and any(a.axisTag == 'wght' for a in font['fvar'].axes)


def _weight(font) -> int:
    try:
        return int(font['OS/2'].usWeightClass)
    except Exception:
        return 400


def find_fonts(explicit: list[str] | None = None):
    """Returns ('variable', path) or ('static', {400: path, 700: path}) or None."""
    paths = [Path(p) for p in (explicit or [])] or _candidates()
    statics: dict[int, Path] = {}
    for p in paths:
        if not p.is_file():
            continue
        try:
            f = _open(p)
        except Exception:
            continue
        name = (f['name'].getDebugName(1) or '') + ' ' + p.name
        if not explicit and not re.search(r'Noto Sans (SC|CJK)|NotoSans(SC|CJK)|Source Han Sans|SourceHanSans', name, re.I):
            continue
        if _is_variable(f):
            return ('variable', p)
        w = _weight(f)
        statics.setdefault(700 if w >= 600 else 400, p)
        if 400 in statics and 700 in statics:
            break
    if statics:
        return ('static', statics)
    return None


def download() -> Path:
    CACHE.mkdir(parents=True, exist_ok=True)
    dst = CACHE / 'NotoSansSC[wght].ttf'
    if dst.exists():
        print('已存在', dst)
        return dst
    print('下载 Noto Sans SC（SIL OFL 1.1）→', dst)
    req = urllib.request.Request(DOWNLOAD_URL, headers={'User-Agent': 'html-deck'})
    with urllib.request.urlopen(req, timeout=120) as r, open(dst, 'wb') as f:
        f.write(r.read())
    return dst


# ---------------------------------------------------------------- subsetting
def _subset(font, chars: set[str]):
    from fontTools import subset
    opts = subset.Options()
    opts.layout_features = ['*']
    opts.hinting = False
    opts.desubroutinize = True
    opts.name_IDs = ['*']
    opts.notdef_outline = True
    opts.ignore_missing_unicodes = True
    sub = subset.Subsetter(options=opts)
    sub.populate(unicodes=sorted(ord(c) for c in chars if ord(c) >= 0x20))
    sub.subset(font)
    return font


def _to_data(font) -> tuple[str, str]:
    try:
        import brotli  # noqa: F401
        font.flavor = 'woff2'
        mime, fmt = 'font/woff2', 'woff2'
    except ImportError:
        font.flavor = 'woff'
        mime, fmt = 'font/woff', 'woff'
    buf = io.BytesIO()
    font.save(buf)
    return f'data:{mime};base64,' + base64.b64encode(buf.getvalue()).decode(), fmt


def font_face_css(chars: set[str], explicit: list[str] | None = None, weights=(400, 700)) -> tuple[str, dict]:
    """Return (css, info). css is '' when no font could be found."""
    from fontTools.varLib import instancer
    src = find_fonts(explicit)
    if not src:
        return '', {'error': '未找到 Noto Sans SC 字体。运行 `python scripts/subset_fonts.py --download`，'
                             '或用 --font 指定 .ttf/.otf/.ttc（可变字体，或 Regular + Bold 两个文件）。'}
    css, sizes = [], {}
    if src[0] == 'variable':
        base = _subset(_open(src[1]), chars)
        for w in weights:
            inst = instancer.instantiateVariableFont(base, {'wght': w}, inplace=False)
            uri, fmt = _to_data(inst)
            sizes[w] = len(uri)
            css.append(f"@font-face{{font-family:'{FAMILY}';font-style:normal;font-weight:{w};font-display:block;src:url({uri}) format('{fmt}')}}")
        used = str(src[1])
    else:
        used = []
        for w in weights:
            p = src[1].get(w) or src[1].get(400) or next(iter(src[1].values()))
            uri, fmt = _to_data(_subset(_open(p), chars))
            sizes[w] = len(uri)
            used.append(str(p))
            css.append(f"@font-face{{font-family:'{FAMILY}';font-style:normal;font-weight:{w};font-display:block;src:url({uri}) format('{fmt}')}}")
    return '\n'.join(css), {'font': used, 'chars': len(chars), 'bytes': sum(sizes.values())}


def collect(texts: list[str], common: bool = False) -> set[str]:
    chars = set(BASE_CHARS)
    shell = ROOT / 'templates' / 'shell.html'
    if shell.exists():
        chars |= chars_from_html(read(shell))
    for t in texts:
        chars |= chars_from_html(t)
    if common:
        chars |= set(gb2312_level1())
    return {c for c in chars if ord(c) >= 0x20 and not (0xD800 <= ord(c) <= 0xDFFF)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('inputs', nargs='*', help='HTML / text files whose characters to include')
    ap.add_argument('--text', default='', help='extra characters')
    ap.add_argument('-o', '--out', default='fonts.css')
    ap.add_argument('--common', action='store_true', help='also include GB2312 level-1 (≈3,755 common hanzi)')
    ap.add_argument('--font', action='append', help='font file(s); repeat for Regular + Bold')
    ap.add_argument('--download', action='store_true', help='download Noto Sans SC into ~/.cache/html-deck and exit')
    a = ap.parse_args()
    if a.download:
        download()
        return
    chars = collect([read(p) for p in a.inputs] + [a.text], a.common)
    css, info = font_face_css(chars, a.font)
    if not css:
        raise SystemExit(info['error'])
    write(a.out, css + '\n')
    print(f"{a.out}: {info['chars']} 字符, {info['bytes'] / 1024:.0f} KB (base64), 字体 {info['font']}")


if __name__ == '__main__':
    main()
