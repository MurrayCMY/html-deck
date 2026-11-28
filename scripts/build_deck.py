"""Build a single-file, offline HTML deck.

  python build_deck.py my-deck/                 # folder with deck.json + slides/*.html
  python build_deck.py slides.html --title 标题  # one file holding <section class="s"> blocks
  python build_deck.py dist/x-v3-编辑于1126.html --readonly --watermark "仅供评估"   # rebuild an edited deck

What it does: wraps slides in templates/shell.html, inlines theme + components CSS,
embeds local images as base64 (large PNG -> WebP), subsets and embeds Noto Sans SC,
fills %%VERSION%% / %%DATE%% / %%TITLE%% tokens, and writes <title>-<version>.html.
An existing output is never overwritten: use --bump (raise the version in deck.json)
or --force.
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import html as htmlmod
import io
import json
import mimetypes
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _deck import TEMPLATES, count_sections, read, write  # noqa: E402
import subset_fonts  # noqa: E402

THEMES = {'forest': TEMPLATES / 'theme.css', 'navy': TEMPLATES / 'themes' / 'navy.css', 'mono': TEMPLATES / 'themes' / 'mono.css'}
WEBP_OVER = 250_000
warnings: list[str] = []


def warn(msg: str):
    warnings.append(msg)


# ---------------------------------------------------------------- assets
_cache: dict[Path, str] = {}


def data_uri(path: Path, max_px: int = 3840) -> str:
    if path in _cache:
        return _cache[path]
    raw = path.read_bytes()
    ext = path.suffix.lower()
    mime = mimetypes.guess_type(path.name)[0] or 'application/octet-stream'
    if ext == '.svg':
        mime = 'image/svg+xml'
    if ext in ('.png', '.jpg', '.jpeg', '.webp', '.bmp', '.tif', '.tiff'):
        try:
            from PIL import Image
            im = Image.open(io.BytesIO(raw))
            big = max(im.size) > max_px
            if big:
                im.thumbnail((max_px, max_px))
            if (ext == '.png' and len(raw) > WEBP_OVER) or ext in ('.bmp', '.tif', '.tiff') or big:
                buf = io.BytesIO()
                if im.mode not in ('RGB', 'RGBA'):
                    im = im.convert('RGBA')
                im.save(buf, 'WEBP', quality=90, method=6)
                if buf.tell() < len(raw) or big:
                    raw, mime = buf.getvalue(), 'image/webp'
        except Exception as e:  # noqa: BLE001
            warn(f'图片处理失败，原样嵌入：{path.name}（{e}）')
    uri = f'data:{mime};base64,' + base64.b64encode(raw).decode()
    _cache[path] = uri
    return uri


def _resolve(ref: str, bases: list[Path]) -> Path | None:
    ref = htmlmod.unescape(ref.strip().strip('"\''))
    ref = ref.split('#')[0].split('?')[0]
    if ref.startswith('file:///'):
        p = Path(ref[8:] if re.match(r'file:///[A-Za-z]:', ref) else ref[7:])
        return p if p.is_file() else None
    for b in bases:
        p = (b / ref)
        if p.is_file():
            return p
    return None


def is_local(ref: str) -> bool:
    r = ref.strip().strip('"\'').lower()
    return bool(r) and not r.startswith(('data:', 'http:', 'https:', '//', '#', 'mailto:', 'tel:', 'javascript:', 'blob:', 'about:'))


def embed_assets(text: str, bases: list[Path], where: str) -> str:
    def sub_attr(m):
        attr, q, ref = m.group(1), m.group(2), m.group(3)
        if ref.strip().lower().startswith(('http:', 'https:', '//')):
            warn(f'{where}: 外链资源 {ref[:80]}（单文件离线时会失效，请下载到 assets/）')
            return m.group(0)
        if not is_local(ref):
            return m.group(0)
        p = _resolve(ref, bases)
        if not p:
            warn(f'{where}: 找不到文件 {ref}')
            return m.group(0)
        return f'{attr}={q}{data_uri(p)}{q}'

    def sub_url(m):
        ref = m.group(1)
        if ref.strip().strip('"\'').lower().startswith(('http:', 'https:', '//')):
            warn(f'{where}: 外链资源 url({ref[:80]})')
            return m.group(0)
        if not is_local(ref):
            return m.group(0)
        p = _resolve(ref, bases)
        if not p:
            warn(f'{where}: 找不到文件 {ref}')
            return m.group(0)
        return f'url({data_uri(p)})'

    text = re.sub(r'\b(src|poster|xlink:href|href)=(["\'])(.*?)\2', lambda m: sub_attr(m) if m.group(1) != 'href' or _is_asset_href(m.group(3)) else m.group(0), text, flags=re.I | re.S)
    text = re.sub(r'url\(\s*((?:"[^"]*")|(?:\'[^\']*\')|[^)]*?)\s*\)', sub_url, text)
    return text


def _is_asset_href(ref: str) -> bool:
    return bool(re.search(r'\.(png|jpe?g|gif|webp|svg|bmp)(\?|#|$)', ref.strip(), re.I))


# ---------------------------------------------------------------- inputs
def extract_page(text: str) -> tuple[str, list[str], dict]:
    """Full HTML page -> (body slides html, head <style> contents, embedded config)."""
    cfg = {}
    m = re.search(r'<script[^>]*id=["\']dk-config["\'][^>]*>(.*?)</script>', text, re.S | re.I)
    if m:
        try:
            cfg = json.loads(m.group(1))
        except json.JSONDecodeError:
            pass
    head = re.search(r'<head\b.*?</head>', text, re.S | re.I)
    styles = []
    if head:
        for sm in re.finditer(r'<style\b([^>]*)>(.*?)</style>', head.group(0), re.S | re.I):
            sid = re.search(r'id=["\']([^"\']+)', sm.group(1))
            sid = sid.group(1) if sid else ''
            if sid in ('dk-shell-css', 'dk-fonts'):
                continue
            styles.append((sid, sm.group(2)))
    deck = re.search(r'<div id=["\']dk-deck["\']>(.*)</div>\s*<script[^>]*id=["\']dk-config', text, re.S | re.I)
    if deck:
        body = deck.group(1)
    else:
        b = re.search(r'<body\b[^>]*>(.*)</body>', text, re.S | re.I)
        body = b.group(1) if b else text
        body = re.sub(r'<script\b.*?</script>', '', body, flags=re.S | re.I)
    return body.strip(), styles, cfg


def bump(v: str) -> str:
    m = re.search(r'(\d+)(?!.*\d)', v)
    if not m:
        return v + '2'
    return v[:m.start()] + str(int(m.group(1)) + 1) + v[m.end():]


def slugify(s: str) -> str:
    s = re.sub(r'[\\/:*?"<>|\s]+', '-', s).strip('-')
    return s or 'deck'


def lint_slides(html: str):
    secs = re.findall(r'<section\b[^>]*>', html, re.I)
    secs = [s for s in secs if re.search(r'class=["\'](?:[^"\']*\s)?s(?:\s|["\'])', s)]
    for n, s in enumerate(secs, 1):
        if 'data-t=' not in s:
            warn(f'第 {n} 个 section 缺少 data-t（缩略图标题）')
        if 'data-g=' not in s:
            warn(f'第 {n} 个 section 缺少 data-g（缩略图分组）')
    if len(re.findall(r'class=["\'][^"\']*\bstage\b', html)) < len(secs):
        warn('有 section 缺少 <div class="stage">')
    for c in sorted(set(re.findall(r'class=["\'][^"\']*\b(dk-[\w-]+)', html))):
        warn(f'幻灯片里使用了保留前缀的类名 .{c}（dk- 前缀留给外壳）')
    return len(secs)


# ---------------------------------------------------------------- build
def build(a) -> Path:
    src = Path(a.src).resolve()
    meta: dict = {}
    custom_css: list[tuple[str, str]] = []
    kept_styles: list[tuple[str, str]] = []
    meta_path = None
    if src.is_dir():
        meta_path = src / 'deck.json'
        if meta_path.exists():
            meta = json.loads(read(meta_path))
        if a.bump:
            meta['version'] = bump(str(meta.get('version', 'v1')))
            write(meta_path, json.dumps(meta, ensure_ascii=False, indent=2) + '\n')
            print('版本号 →', meta['version'])
        sdir = src / meta.get('slides', 'slides')
        files = sorted(sdir.glob('*.html')) if sdir.is_dir() else []
        if not files:
            raise SystemExit(f'{sdir} 里没有 .html 幻灯片')
        parts = []
        for f in files:
            body, styles, _ = extract_page(read(f)) if re.search(r'<html|<body', read(f)[:2000], re.I) else (read(f), [], {})
            custom_css += [(f.name, s) for _, s in styles]
            parts.append(f'<!-- {f.name} -->\n' + embed_assets(body, [f.parent, src, src / 'assets'], f.name))
        slides = '\n'.join(parts)
        for c in meta.get('css', []) or []:
            p = src / c
            if p.is_file():
                custom_css.append((c, embed_assets(read(p), [p.parent, src], c)))
            else:
                warn(f'deck.json css 文件不存在：{c}')
        base_dir = src
        default_name = None
    else:
        text = read(src)
        body, styles, cfg = extract_page(text) if re.search(r'<html|<body', text[:4000], re.I) else (text, [], {})
        meta.update({k: v for k, v in cfg.items() if k in ('title', 'version', 'theme', 'watermark', 'lang')})
        for sid, s in styles:
            if sid in ('dk-theme', 'dk-components') and not a.theme:
                kept_styles.append((sid, s))
            elif sid not in ('dk-theme', 'dk-components'):
                custom_css.append((sid, s))
        slides = embed_assets(body, [src.parent], src.name)
        base_dir = src.parent
        default_name = re.sub(r'-(编辑于|edited).*$', '', src.stem)
        if a.bump:
            meta['version'] = bump(str(meta.get('version', 'v1')))

    title = a.title or meta.get('title') or 'Untitled deck'
    version = a.version or str(meta.get('version', 'v1'))
    date = a.date or (meta.get('date') if meta.get('date') not in (None, '', 'auto') else dt.date.today().isoformat())
    lang = a.lang or meta.get('lang') or 'zh'
    readonly = a.readonly or bool(meta.get('readonly'))
    watermark = a.watermark if a.watermark is not None else meta.get('watermark', '')

    for tok, val in (('%%VERSION%%', version), ('%%DATE%%', date), ('%%TITLE%%', htmlmod.escape(title))):
        slides = slides.replace(tok, val)
    n = lint_slides(slides)
    if not n:
        raise SystemExit('没有找到 <section class="s"> 幻灯片')

    # css
    theme_name = a.theme or meta.get('theme') or 'forest'
    style_blocks = []
    if kept_styles and not a.theme:
        style_blocks += kept_styles
    else:
        tp = THEMES.get(theme_name) or (base_dir / theme_name)
        if not Path(tp).is_file():
            raise SystemExit(f'主题不存在：{theme_name}（可选 forest / navy / mono 或 CSS 路径）')
        style_blocks.append(('dk-theme', read(tp)))
        style_blocks.append(('dk-components', read(TEMPLATES / 'components.css')))
    if custom_css:
        style_blocks.append(('dk-custom', '\n'.join(s for _, s in custom_css)))

    cfg = {'title': title, 'version': version, 'date': date, 'lang': lang, 'readonly': readonly, 'watermark': watermark or '',
           'theme': theme_name, 'built': dt.datetime.now().isoformat(timespec='seconds'), 'generator': 'html-deck'}
    shell = read(TEMPLATES / 'shell.html')
    html_lang = 'en' if lang == 'en' else 'zh-CN'

    def assemble(fonts_css: str) -> str:
        head = ''
        if fonts_css:
            head += f'<style id="dk-fonts">{fonts_css}</style>\n'
        head += '\n'.join(f'<style id="{sid}">\n{css}\n</style>' for sid, css in style_blocks)
        cfg_json = json.dumps(cfg, ensure_ascii=False).replace('</', '<\\/')
        return (shell.replace('%%LANG%%', html_lang).replace('%%TITLE%%', htmlmod.escape(title))
                .replace('%%HEAD%%', head).replace('%%CONFIG%%', cfg_json).replace('%%SLIDES%%', slides))

    page = assemble('')
    font_info = {}
    if not a.no_fonts:
        chars = subset_fonts.collect([page, watermark or '', title], common=a.common_chars or bool(meta.get('commonChars')))
        css, font_info = subset_fonts.font_face_css(chars, a.font)
        if css:
            page = assemble(css)
        elif lang != 'en':
            warn(font_info['error'] + ' 本次未嵌入字体。')

    # output path
    if a.out:
        out = Path(a.out)
    else:
        name = slugify(meta.get('name') or default_name or title)
        name = f'{name}-{version}' + ('-readonly' if readonly else '') + '.html'
        out = (base_dir / meta.get('output', 'dist') / name) if src.is_dir() else (base_dir / name)
    out = out.resolve()
    if out == src:
        raise SystemExit('输出文件与输入相同，已停止。请用 --bump、--version 或 -o 指定新文件名')
    if out.exists() and not a.force:
        raise SystemExit(f'{out} 已存在，不覆盖已有版本。用 --bump 升版本号，或 --force 强制覆盖。')
    write(out, page)

    print(f'✓ {out}')
    print(f'  {n} 页 · 版本 {version} · {date} · {len(page.encode()) / 1048576:.1f} MB'
          + (' · 只读' if readonly else '') + (f' · 水印「{watermark}」' if watermark else ''))
    if font_info.get('chars'):
        print(f"  字体：{font_info['chars']} 字符，{font_info['bytes'] / 1024:.0f} KB")
    for w in warnings:
        print('  ! ' + w)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('src', help='deck folder (deck.json + slides/) or an .html file')
    ap.add_argument('-o', '--out')
    ap.add_argument('--title')
    ap.add_argument('--version', help='e.g. v3 (default: deck.json or v1)')
    ap.add_argument('--date', help='YYYY-MM-DD (default: today)')
    ap.add_argument('--bump', action='store_true', help='raise the version number in deck.json, then build')
    ap.add_argument('--theme', help='forest | navy | mono | path/to/theme.css')
    ap.add_argument('--lang', choices=('zh', 'en'), help='UI language: zh (default) | en')
    ap.add_argument('--readonly', action='store_true', help='no edit mode (for sending outside)')
    ap.add_argument('--watermark', help='watermark on every slide, on screen and in PDF')
    ap.add_argument('--common-chars', action='store_true', help='also embed GB2312 level-1 hanzi (+~1.3 MB) so edits keep the font')
    ap.add_argument('--font', action='append', help='font file(s) to subset')
    ap.add_argument('--no-fonts', action='store_true')
    ap.add_argument('--force', action='store_true', help='overwrite an existing output file')
    build(ap.parse_args())


if __name__ == '__main__':
    main()
