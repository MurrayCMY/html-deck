"""Pre-flight check for a built deck: overflow, missing glyphs, external resources, page count,
copy rules, JS errors. Writes one screenshot per slide, an overview sheet and a Markdown report
an agent can read and act on.

  python check_deck.py dist/deck-v3.html                 # -> dist/deck-v3-check/report.md
  python check_deck.py deck.html --rules my-rules.json --margin 120 --no-shots

Exit code 1 when there are errors (overflow, clipped text, missing glyphs, external resources,
JS errors). Warnings (copy rules, safe-margin) do not fail the run.
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _deck import launch_browser, open_deck, read, write  # noqa: E402

DEFAULT_RULES = {
    'banned': ['TODO', 'TBD', 'XXX', '待补充', '待定', 'lorem ipsum', 'Lorem ipsum'],
    'halfwidth_punct': True,
    'number_unit_space': True,
    'fullwidth_alnum': True,
    'repeated_punct': True,
    'units': ['%', '‰', '元', '万', '亿', '倍', '个', '家', '次', '人', '天', '年', '月', '日', '周',
              '小时', '分钟', '秒', '台', '条', '项', '款', '张', '件', '吨', '公里', '平方米'],
    'ignore': [],
}

MEASURE_JS = r"""
(k) => {
  const S = [...document.querySelectorAll('#dk-deck section.s')];
  const s = S[k], stage = s.querySelector('.stage') || s;
  const sr = stage.getBoundingClientRect(), sc = sr.width / 1920;
  const X = r => ({x: Math.round((r.left - sr.left) / sc), y: Math.round((r.top - sr.top) / sc),
                   w: Math.round(r.width / sc), h: Math.round(r.height / sc)});
  const skip = e => e.closest('.notes,[data-dk-rt],script,style');
  const desc = e => {
    let d = e.tagName.toLowerCase();
    if (e.classList.length) d += '.' + [...e.classList].filter(c => !c.startsWith('dk-')).join('.');
    return d;
  };
  const snip = e => (e.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 40);
  const issues = [];
  // 2) text outside the canvas / clipped by an overflow:hidden ancestor / outside the safe margin
  const walker = document.createTreeWalker(stage, NodeFilter.SHOW_TEXT);
  const seen = new Set(), overSeen = new Set(); const chars = new Set(); const texts = [];
  let n;
  while ((n = walker.nextNode())) {
    const p = n.parentElement;
    if (!p || skip(p) || !n.textContent.trim()) continue;
    const cs = getComputedStyle(p);
    if (cs.visibility === 'hidden' || cs.display === 'none') continue;
    for (const ch of n.textContent) chars.add(ch);
    texts.push({el: desc(p), text: n.textContent.replace(/\s+/g, ' ').trim()});
    const rg = document.createRange(); rg.selectNodeContents(n);
    const rects = [...rg.getClientRects()].filter(r => r.width > 0 && r.height > 0);
    if (!rects.length) continue;
    const u = rects.reduce((a, r) => ({l: Math.min(a.l, r.left), t: Math.min(a.t, r.top), r: Math.max(a.r, r.right), b: Math.max(a.b, r.bottom)}),
                           {l: 1e9, t: 1e9, r: -1e9, b: -1e9});
    const box = {x: Math.round((u.l - sr.left) / sc), y: Math.round((u.t - sr.top) / sc), w: Math.round((u.r - u.l) / sc), h: Math.round((u.b - u.t) / sc)};
    const key = desc(p) + box.x + ',' + box.y;
    if (seen.has(key)) continue; seen.add(key);
    // overflow: text lines extend beyond a box that contains them in normal flow
    const fs = parseFloat(cs.fontSize) || 16, tolV = Math.max(3, fs * 0.35);
    let a0 = p, ov = null;
    while (a0 && a0 !== stage.parentElement) {
      const ar = a0.getBoundingClientRect(), ac = getComputedStyle(a0);
      if (ac.display !== 'inline' && ar.width > 0) {
        const db = (u.b - ar.bottom) / sc, dr = (u.r - ar.right) / sc, dt = (ar.top - u.t) / sc, dl = (ar.left - u.l) / sc;
        if (db > tolV || dt > tolV || dr > 3 || dl > 3) {
          ov = {el: desc(a0), detail: [db > tolV ? `下方超出 ${Math.round(db)}px` : '', dr > 3 ? `右侧超出 ${Math.round(dr)}px` : '',
                                       dt > tolV ? `上方超出 ${Math.round(dt)}px` : '', dl > 3 ? `左侧超出 ${Math.round(dl)}px` : ''].filter(Boolean).join(' ')};
          break;
        }
      }
      if (/(absolute|fixed)/.test(ac.position) || /(hidden|clip|auto|scroll)/.test(ac.overflowX + ac.overflowY)) break;
      a0 = a0.parentElement;
    }
    if (ov && !overSeen.has(ov.el + ov.detail)) { overSeen.add(ov.el + ov.detail); issues.push({kind: 'overflow', el: ov.el, text: snip(p), box, detail: '文字超出 ' + ov.el + '：' + ov.detail}); }
    if (box.x < -1 || box.y < -1 || box.x + box.w > 1921 || box.y + box.h > 1081) {
      issues.push({kind: 'offcanvas', el: desc(p), text: snip(p), box}); continue;
    }
    let a = p, clipped = false;
    while (a && a !== stage) {
      const ac = getComputedStyle(a);
      if (/(hidden|clip|auto|scroll)/.test(ac.overflowX + ac.overflowY)) {
        const ar = a.getBoundingClientRect();
        if (u.l < ar.left - 1 || u.t < ar.top - 1 || u.r > ar.right + 1 || u.b > ar.bottom + 1) { clipped = desc(a); break; }
      }
      a = a.parentElement;
    }
    if (clipped) { issues.push({kind: 'clipped', el: desc(p), text: snip(p), box, detail: '被 ' + clipped + ' 裁切'}); continue; }
    if (window.__dkMargin > 0 && !p.closest('.foot,[data-bleed],.e')) {
      const m = window.__dkMargin;
      const tv = Math.max(2, fs * 0.25);
      if (box.x < m - 2 || box.y < m - tv || box.x + box.w > 1920 - m + 2 || box.y + box.h > 1080 - m + tv)
        issues.push({kind: 'margin', el: desc(p), text: snip(p), box, detail: `进入 ${m}px 安全边距`});
    }
  }
  // 3) small text & missing .t on editable text blocks
  stage.querySelectorAll('*').forEach(e => {
    if (skip(e) || !e.childNodes.length) return;
    const own = [...e.childNodes].some(c => c.nodeType === 3 && c.textContent.trim());
    if (!own) return;
    const fs = parseFloat(getComputedStyle(e).fontSize);
    if (fs < window.__dkMinFont) issues.push({kind: 'smallfont', el: desc(e), text: snip(e), detail: `字号 ${fs}px`});
  });
  const frame = stage.querySelector('.frame');
  if (frame) {
    frame.querySelectorAll('h1,h2,h3,h4,p,ul,ol,.metric .num').forEach(e => {
      if (skip(e) || e.closest('.t,.e,.badge,.chapter-no') || e.classList.contains('t')) return;
      if (!(e.textContent || '').trim()) return;
      issues.push({kind: 'uneditable', el: desc(e), text: snip(e), detail: '缺少 class="t"（编辑模式下不可修改）'});
    });
  }
  for (const ch of (s.dataset.t || '') + (s.dataset.g || '')) chars.add(ch);
  return {issues, chars: [...chars].join(''), texts, title: s.dataset.t || '', group: s.dataset.g || '',
          hidden: s.hasAttribute('data-hidden'), hasNotes: !!s.querySelector('.notes')};
}
"""

KIND = {'overflow': ('错误', '文字溢出'), 'offcanvas': ('错误', '超出画布'), 'clipped': ('错误', '文字被裁切'),
        'margin': ('警告', '安全边距'), 'smallfont': ('警告', '字号过小'), 'glyph': ('错误', '缺字'),
        'copy': ('警告', '文案'), 'meta': ('警告', '页面信息'), 'uneditable': ('警告', '未标可编辑')}


def font_cmap(html: str) -> set[int] | None:
    m = re.search(r'<style id="dk-fonts">(.*?)</style>', html, re.S)
    if not m:
        return None
    from fontTools.ttLib import TTFont
    cps: set[int] = set()
    for b64 in re.findall(r'url\(data:font/[\w-]+;base64,([A-Za-z0-9+/=]+)\)', m.group(1)):
        f = TTFont(io.BytesIO(base64.b64decode(b64)))
        cps |= set(f.getBestCmap() or {})
    return cps


def external_refs(html: str) -> tuple[list[str], list[str]]:
    body = re.sub(r'data:[\w/+.-]+;base64,[A-Za-z0-9+/=]+', '', html)
    res, links = [], []
    for m in re.finditer(r'<(\w+)\b[^>]*?\b(src|href|poster|data)\s*=\s*["\']((?:https?:)?//[^"\']+)', body, re.I):
        (links if m.group(1).lower() == 'a' else res).append(f'<{m.group(1)} {m.group(2)}> {m.group(3)}')
    for m in re.finditer(r'url\(\s*["\']?((?:https?:)?//[^)"\']+)', body, re.I):
        res.append(f'url() {m.group(1)}')
    for m in re.finditer(r'@import\s+(?:url\()?["\']?([^"\');]+)', body, re.I):
        res.append(f'@import {m.group(1)}')
    return sorted(set(res)), sorted(set(links))


def copy_issues(text: str, rules: dict) -> list[str]:
    out = []
    for pat in rules.get('ignore', []):
        text = re.sub(pat, '', text)
    han = r'[㐀-鿿]'
    if rules.get('halfwidth_punct'):
        for m in re.finditer(rf'{han}[,;:!?]|[,;:!?](?={han})|{han}\(|\)(?={han})', text):
            out.append(f'半角标点「{m.group(0)}」，中文语境用全角')
    if rules.get('number_unit_space'):
        units = '|'.join(re.escape(u) for u in sorted(rules.get('units', []), key=len, reverse=True))
        if units:
            for m in re.finditer(rf'\d[  ]+(?:{units})', text):
                out.append(f'数字与单位之间有空格「{m.group(0)}」')
    if rules.get('fullwidth_alnum'):
        for m in re.finditer(r'[０-９Ａ-Ｚａ-ｚ]+', text):
            out.append(f'全角字母数字「{m.group(0)}」，改用半角')
    if rules.get('repeated_punct'):
        for m in re.finditer(r'([，。、；：！？])\1+', text):
            out.append(f'重复标点「{m.group(0)}」')
    for w in rules.get('banned', []):
        if w and w in text:
            out.append(f'禁用词「{w}」')
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('deck')
    ap.add_argument('-o', '--out', help='output folder (default: <deck>-check/)')
    ap.add_argument('--rules', help='JSON copy rules (see references/check-rules.example.json)')
    ap.add_argument('--lang', choices=('zh', 'en'), help='copy-check language (default: from dk-config or zh)')
    ap.add_argument('--margin', type=int, default=120, help='safe margin in px; 0 disables')
    ap.add_argument('--min-font', type=float, default=15)
    ap.add_argument('--no-shots', action='store_true')
    ap.add_argument('--include-hidden-shots', action='store_true', default=True)
    a = ap.parse_args()

    deck = Path(a.deck).resolve()
    html = read(deck)
    cfg_m = re.search(r'<script[^>]*id=["\']dk-config["\'][^>]*>(.*?)</script>', html, re.S | re.I)
    deck_cfg = json.loads(cfg_m.group(1)) if cfg_m else {}
    lang = a.lang or deck_cfg.get('lang') or 'zh'
    out = Path(a.out) if a.out else deck.with_name(deck.stem + '-check')
    shots = out / 'shots'
    if not a.no_shots:
        shots.mkdir(parents=True, exist_ok=True)
        for old in shots.glob('*.png'):
            old.unlink()
    rules = dict(DEFAULT_RULES)
    if lang == 'en':
        rules.update({'halfwidth_punct': False, 'number_unit_space': False, 'fullwidth_alnum': False, 'repeated_punct': False})
    if a.rules:
        rules.update(json.loads(read(a.rules)))

    from playwright.sync_api import sync_playwright
    cmap = font_cmap(html)
    res_ext, link_ext = external_refs(html)
    net: list[str] = []
    per: list[dict] = []
    with sync_playwright() as p:
        b = launch_browser(p)
        page, errs = open_deck(b, deck)
        page.on('request', lambda r: net.append(r.url) if r.url.startswith(('http:', 'https:')) else None)
        page.add_style_tag(content='*{animation:none!important;transition:none!important}')
        page.evaluate(f'window.__dkMargin={a.margin};window.__dkMinFont={a.min_font}')
        page.evaluate("document.body.classList.add('dk-allsteps')")
        labels = page.evaluate('dk.labels()')
        state = page.evaluate('dk.state()')
        for k in range(state['total']):
            page.evaluate(f'dk.go({k})')
            page.wait_for_timeout(60)
            r = page.evaluate(MEASURE_JS, k)
            lab = labels[k] if labels[k] is not None else f'隐藏{k + 1}'
            r['label'] = lab
            r['index'] = k
            if cmap is not None:
                miss = sorted({c for c in r['chars'] if not c.isspace() and ord(c) >= 0x20 and ord(c) not in cmap})
                if miss:
                    r['issues'].append({'kind': 'glyph', 'text': ''.join(miss), 'detail': f'{len(miss)} 个字符不在嵌入字体里'})
            seen_copy = set()
            for t in r['texts']:
                for msg in copy_issues(t['text'], rules):
                    if msg not in seen_copy:
                        seen_copy.add(msg)
                        r['issues'].append({'kind': 'copy', 'el': t['el'], 'text': t['text'][:40], 'detail': msg})
            if not r['title']:
                r['issues'].append({'kind': 'meta', 'detail': '缺少 data-t（缩略图标题）'})
            if not r['group']:
                r['issues'].append({'kind': 'meta', 'detail': '缺少 data-g（缩略图分组）'})
            if not a.no_shots:
                name = (f'{int(lab):02d}' if lab.isdigit() else lab) + '.png'
                r['shot'] = f'shots/{name}'
                page.screenshot(path=str(shots / name))
            per.append(r)
        page.close()
        b.close()

    errors = sum(1 for r in per for i in r['issues'] if KIND[i['kind']][0] == '错误')
    has_cjk = any(0x4E00 <= ord(c) <= 0x9FFF for r in per for c in r['chars'])
    need_font = cmap is None and (lang != 'en' or has_cjk)
    errors += len(res_ext) + len(errs) + (1 if need_font else 0)
    warns = sum(1 for r in per for i in r['issues'] if KIND[i['kind']][0] == '警告')
    vis = [r for r in per if not r['hidden']]
    n_app = sum(1 for r in vis if r['label'].startswith('A'))
    n_notes = sum(1 for r in per if r['hasNotes'])
    no_notes = [r['label'] for r in per if not r['hasNotes']]

    if not a.no_shots and per:
        try:
            from PIL import Image
            tw, th, cols = 480, 270, 4
            rows = (len(per) + cols - 1) // cols
            sheet = Image.new('RGB', (cols * (tw + 16) + 16, rows * (th + 16) + 16), (30, 34, 36))
            for n, r in enumerate(per):
                im = Image.open(out / r['shot']).convert('RGB').resize((tw, th))
                if r['hidden']:
                    im = Image.blend(im, Image.new('RGB', im.size, (30, 34, 36)), .6)
                sheet.paste(im, (16 + (n % cols) * (tw + 16), 16 + (n // cols) * (th + 16)))
            sheet.save(out / 'overview.png')
        except Exception as e:  # noqa: BLE001
            print('overview 生成失败：', e)

    L = [f'# Deck 自检报告：{deck.name}', '',
         f'- 结果：**{"通过" if errors == 0 else "未通过"}**（错误 {errors} · 警告 {warns}）',
         f'- 页数：共 {len(per)} 页；可见 {len(vis)} 页（正文 {len(vis) - n_app}，附录 {n_app}）；隐藏 {len(per) - len(vis)} 页',
         f'- 演讲备注：{n_notes}/{len(per)} 页有备注' + (f'（无备注：{", ".join(no_notes)}）' if no_notes else ''),
         f'- 嵌入字体：{"有（" + str(len(cmap)) + " 个字符）" if cmap is not None else ("无需（纯英文）" if not need_font else "**没有**（运行 build_deck.py 时会自动嵌入）")}',
         f'- 外链资源：{len(res_ext)} 个' + ('' if not res_ext else '（单文件应为 0）'),
         f'- JS 错误：{len(errs)} 个', '']
    if not a.no_shots:
        L += ['总览图：`overview.png`；逐页截图在 `shots/`。', '']
    if errs:
        L += ['## JS 错误', ''] + [f'- `{e}`' for e in errs] + ['']
    if res_ext or net:
        L += ['## 外链资源（必须改为本地文件）', ''] + [f'- {x}' for x in res_ext] + [f'- 运行时请求 {u}' for u in sorted(set(net)) if u not in ' '.join(res_ext)] + ['']
    if link_ext:
        L += ['## 超链接（信息，不算错误）', ''] + [f'- {x}' for x in link_ext] + ['']
    L += ['## 逐页结果', '']
    for r in per:
        tag = '（隐藏）' if r['hidden'] else ''
        head = f"### {r['label']} · {r['title'] or '（无标题）'}{tag}"
        if not r['issues']:
            L += [head + ' ✓', '']
            continue
        L += [head, '']
        if r.get('shot'):
            L += [f"截图：`{r['shot']}`", '']
        for i in r['issues']:
            sev, name = KIND[i['kind']]
            where = f" `{i['el']}`" if i.get('el') else ''
            box = f" @({i['box']['x']},{i['box']['y']} {i['box']['w']}×{i['box']['h']})" if i.get('box') else ''
            txt = f"「{i['text']}」" if i.get('text') else ''
            L.append(f"- [{sev}] {name}{where}{box} {txt} {i.get('detail', '')}".rstrip())
        L.append('')
    L += ['## 修复建议', '',
          '- 文字溢出 / 被裁切：缩短文案、减少条目，或改用更大的版式；不要把字号降到 15px 以下。',
          '- 缺字：重新运行 build_deck.py（会按最终文字重新生成字体子集）；编辑后另存的文件也需要重新构建。',
          '- 外链：下载到 deck 的 assets/ 目录，用相对路径引用，构建时会自动嵌入。',
          '- 文案：按提示改成全角标点、去掉数字与单位之间的空格；规则可用 --rules 自定义。', '']
    write(out / 'report.md', '\n'.join(L))
    write(out / 'report.json', json.dumps({'deck': str(deck), 'errors': errors, 'warnings': warns, 'external': res_ext,
                                           'js_errors': errs, 'slides': [{k: v for k, v in r.items() if k not in ('chars', 'texts')} for r in per]},
                                          ensure_ascii=False, indent=1))
    print(f"{'✓ 通过' if errors == 0 else '✗ 未通过'}：错误 {errors} · 警告 {warns} · {len(per)} 页 → {out / 'report.md'}")
    sys.exit(1 if errors else 0)


if __name__ == '__main__':
    main()
