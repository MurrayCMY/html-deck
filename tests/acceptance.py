"""Acceptance tests (handoff checklist §8 + P1 features). Run from the repo root:

  python tests/acceptance.py            # all
  python tests/acceptance.py 3 7        # selected items

Outputs go to tests/out/ (git-ignored). Item 9 needs Microsoft PowerPoint (Windows) to render
the reference images; it is skipped elsewhere. Item 10 reads extra forbidden terms from the
HTML_DECK_PRIVATE_TERMS env var or tests/.private-terms (one per line, git-ignored), so the
terms themselves never land in the repository.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
from _deck import file_url, launch_browser  # noqa: E402

OUT = ROOT / 'tests' / 'out'
PY = sys.executable
results: list[tuple[str, bool, str]] = []


def run(*args, ok=True):
    r = subprocess.run([PY, *map(str, args)], cwd=ROOT, capture_output=True, text=True, encoding='utf-8')
    if ok and r.returncode != 0:
        raise AssertionError(f'{args} failed:\n{r.stdout}\n{r.stderr}')
    return r


def check(name, cond, detail=''):
    results.append((name, bool(cond), detail))
    print(('  ✓ ' if cond else '  ✗ ') + name + (f' — {detail}' if detail and not cond else ''))


def deck_build(src, *extra, name=None):
    out = OUT / (name or (Path(src).stem + '.html'))
    if out.exists():
        out.unlink()
    run(ROOT / 'scripts/build_deck.py', src, '-o', out, '--force', *extra)
    return out


def new_page(browser, path, w=1920, h=1080, query='', **kw):
    ctx = browser.new_context(viewport={'width': w, 'height': h}, accept_downloads=True, **kw)
    page = ctx.new_page()
    errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.goto(file_url(path) + (('?' + query) if query else ''))
    page.wait_for_function('window.dk && document.fonts.status === "loaded"')
    return ctx, page, errs


def st(page):
    return page.evaluate('dk.state()')


# ---------------------------------------------------------------- items
def item1(b, demo):
    ctx, p, errs = new_page(b, demo)
    s0 = st(p)
    check('1 打开无 JS 错误', not errs, str(errs))
    p.mouse.move(500, 500)
    p.keyboard.press('ArrowRight'); check('1 → 下一页', st(p)['index'] == 1)
    p.keyboard.press('ArrowLeft'); check('1 ← 上一页', st(p)['index'] == 0)
    p.keyboard.press('Space'); check('1 空格下一页', st(p)['index'] == 1)
    p.mouse.click(1700, 500); check('1 点击右侧下一页', st(p)['index'] == 2)
    p.mouse.click(100, 500); check('1 点击左侧上一页', st(p)['index'] == 1)
    p.keyboard.press('g'); check('1 G 打开缩略图', p.evaluate("document.getElementById('dk-grid').classList.contains('dk-open')"))
    p.keyboard.press('Escape')
    p.keyboard.press('f'); p.wait_for_timeout(300)
    check('1 F 全屏', p.evaluate('!!document.fullscreenElement'))
    p.keyboard.press('f'); p.wait_for_timeout(300)
    p.keyboard.press('b'); check('1 B 黑屏', p.evaluate("document.getElementById('dk-black').classList.contains('dk-on')"))
    p.keyboard.press('x'); check('1 任意键恢复黑屏', not p.evaluate("document.getElementById('dk-black').classList.contains('dk-on')"))
    p.keyboard.press('?'); check('1 ? 帮助', p.evaluate("document.getElementById('dk-help').classList.contains('dk-on')"))
    p.keyboard.press('Escape'); check('1 Esc 关闭帮助', not p.evaluate("document.getElementById('dk-help').classList.contains('dk-on')"))
    for k in '12':
        p.keyboard.press(k)
    p.keyboard.press('Enter'); check('1 数字 12 + Enter 跳页', p.evaluate('dk.labels()[dk.state().index]') == '12')
    p.keyboard.press('a'); p.keyboard.press('2'); p.keyboard.press('Enter')
    check('1 A2 + Enter 跳附录', p.evaluate('dk.labels()[dk.state().index]') == 'A2')
    p.keyboard.press('Home'); check('1 Home 第一页', st(p)['index'] == 0)
    # data-step on slide 4
    p.evaluate('dk.go(3)')
    vis = lambda: p.evaluate("[...document.querySelectorAll('section.s.dk-on [data-step]')].filter(e=>e.classList.contains('dk-shown')).length")
    check('1 逐步出现：进入时 0 步', vis() == 0)
    p.keyboard.press('ArrowRight'); p.keyboard.press('ArrowRight')
    check('1 逐步出现：→ 两次出现 2 步且未翻页', vis() == 2 and st(p)['index'] == 3)
    p.keyboard.press('ArrowRight'); p.keyboard.press('ArrowRight')
    check('1 逐步出现：步骤完后翻到下一页', st(p)['index'] == 4)
    p.evaluate('dk.go(2)'); p.goto(file_url(demo) + '#3'); p.reload(); p.wait_for_function('window.dk')
    check('1 URL #页码 刷新后停留', p.evaluate('dk.labels()[dk.state().index]') == '3')
    ctx.close()


def item2(b, demo):
    ctx, p, _ = new_page(b, demo)
    p.keyboard.press('g')
    groups = p.evaluate("[...document.querySelectorAll('#dk-grid .dk-gt')].map(e=>e.textContent)")
    expect = []
    for g in p.evaluate("[...document.querySelectorAll('#dk-deck section.s')].map(s=>s.dataset.g)"):
        if not expect or expect[-1] != g:
            expect.append(g)
    check('2 缩略图按章节分组', groups == expect, f'{groups} vs {expect}')
    n = p.evaluate("document.querySelectorAll('#dk-grid .dk-th').length")
    check('2 缩略图数量 = 页数', n == st(p)['total'])
    overlap = p.evaluate("""(()=>{const r=[...document.querySelectorAll('#dk-grid .dk-th')].slice(0,4).map(e=>e.getBoundingClientRect());
        return r.some((a,i)=>r.some((b,j)=>i<j&&Math.abs(a.left-b.left)<5&&Math.abs(a.top-b.top)<5))})()""")
    check('2 缩略图没有叠在一起', not overlap)
    p.click('#dk-grid .dk-th[data-i="6"]')
    check('2 点击缩略图跳转', st(p)['index'] == 6 and not p.evaluate("document.getElementById('dk-grid').classList.contains('dk-open')"))
    p.keyboard.press('g'); p.keyboard.press('ArrowRight'); p.keyboard.press('Enter')
    check('2 方向键 + Enter 打开', st(p)['index'] == 7)
    p.keyboard.press('g'); p.keyboard.press('Escape')
    check('2 Esc 关闭后 DOM 清空', p.evaluate("document.getElementById('dk-grid').children.length") == 0)
    ctx.close()


def item3(b, demo):
    ctx, p, errs = new_page(b, demo)
    p.evaluate('dk.go(1)')
    p.keyboard.press('e')
    check('3 E 进入编辑', st(p)['editing'])
    t = p.locator('section.s.dk-on h2.title')
    t.click()
    p.keyboard.press('End')
    p.keyboard.type('（已修改）')
    p.keyboard.press('ArrowRight')
    check('3 焦点在文字里时方向键不翻页', st(p)['index'] == 1)
    with p.expect_download() as dl:
        p.keyboard.press('Control+s')
    saved = OUT / 'edited.html'
    dl.value.save_as(saved)
    check('3 另存文件名带“编辑于”', '编辑于' in dl.value.suggested_filename, dl.value.suggested_filename)
    p.keyboard.press('Escape'); p.keyboard.press('e')
    html = re.sub(r'<(script|style)\b.*?</\1>', '', saved.read_text(encoding='utf-8'), flags=re.S)
    check('3 新文件无 contenteditable 残留', 'contenteditable' not in html)
    check('3 新文件无控制条 / 缩略图残留', 'id="dk-ctrl"' not in html and 'id="dk-grid"' not in html and 'data-dk-rt' not in html)
    check('3 新文件无 dk- 运行时类名', not re.search(r'class="[^"]*\bdk-(on|editing|shown|hidecur)', html))
    ctx2, p2, errs2 = new_page(b, saved)
    check('3 新文件能演示（无错误、控制条重建）', not errs2 and p2.evaluate("!!document.getElementById('dk-ctrl')"))
    p2.evaluate('dk.go(1)')
    check('3 改动保留', '（已修改）' in p2.inner_text('section.s.dk-on h2.title'))
    p2.keyboard.press('ArrowRight'); check('3 新文件可翻页', st(p2)['index'] == 2)
    ctx.close(); ctx2.close()
    return saved


def item4(b, demo):
    pdf = OUT / 'demo.pdf'
    run(ROOT / 'scripts/export_pdf.py', demo, '-o', pdf, '--watermark', '仅供评估 · 测试水印')
    ctx, p, _ = new_page(b, demo)
    visible = st(p)['visible']
    ctx.close()
    try:
        import fitz  # PyMuPDF, optional
        d = fitz.open(pdf)
        check('4 PDF 页数 = 可见页数', len(d) == visible, f'{len(d)} vs {visible}')
        sizes = {(round(pg.rect.width * 4 / 3), round(pg.rect.height * 4 / 3)) for pg in d}
        check('4 每页 1920×1080', sizes == {(1920, 1080)}, str(sizes))
        check('4 每页都有水印', all('测试水印' in pg.get_text() for pg in d))
        pdf2 = OUT / 'demo-noapp.pdf'
        run(ROOT / 'scripts/export_pdf.py', demo, '-o', pdf2, '--no-appendix', '--hidden')
        check('4 不含附录 + 含隐藏页', len(fitz.open(pdf2)) == visible - 2 + 1)
    except ImportError:
        n = len(re.findall(rb'/Type\s*/Page(?![s\w])', pdf.read_bytes()))
        check('4 PDF 页数 = 可见页数（未装 PyMuPDF，未检查水印）', n == visible)
    ctx, p, _ = new_page(b, demo)
    p.mouse.move(400, 400); p.keyboard.press('p')
    check('4 P 打开导出对话框', p.evaluate("document.getElementById('dk-dlg').classList.contains('dk-on')"))
    p.keyboard.press('Escape')
    ctx.close()
    ctx, p, _ = new_page(b, demo, query='wm=' + 'ABC 内部资料')
    n = p.evaluate("[...document.querySelectorAll('#dk-deck .stage')].filter(s=>s.querySelector('.dk-wm')).length")
    check('4 ?wm= 每页屏幕水印', n == st(p)['total'])
    ctx.close()


def item5(b):
    ro = deck_build(ROOT / 'examples/demo-deck', '--readonly', '--watermark', '只读测试', name='demo-readonly.html')
    ctx, p, _ = new_page(b, ro)
    p.mouse.move(300, 300)
    check('5 只读版没有编辑按钮', p.evaluate("!document.querySelector('#dk-ctrl [data-a=edit]')"))
    p.keyboard.press('e')
    check('5 只读版 E 无效', not st(p)['editing'] and p.evaluate("!document.querySelector('[contenteditable]')"))
    got = []
    p.on('download', lambda d: got.append(d))
    p.keyboard.press('Control+s'); p.wait_for_timeout(500)
    check('5 只读版 Ctrl+S 不下载', not got)
    check('5 只读版默认带水印', p.evaluate("!!document.querySelector('#dk-deck .dk-wm')"))
    ctx.close()


def item6(b, demo):
    ctx, p, errs = new_page(b, demo)
    p.mouse.move(400, 400)
    with ctx.expect_page() as pop:
        p.keyboard.press('s')
    pw = pop.value
    pw.wait_for_selector('#cur .stage')
    check('6 S 打开演讲者视图', True)
    check('6 演讲者视图显示备注', '开场' in pw.inner_text('#notes'))
    p.keyboard.press('ArrowRight'); pw.wait_for_timeout(150)
    check('6 主窗口翻页 → 演讲者视图同步', pw.inner_text('#pl').startswith('02'))
    pw.keyboard.press('ArrowRight'); p.wait_for_timeout(150)
    check('6 演讲者视图翻页 → 主窗口同步', st(p)['index'] == 2)
    check('6 下一页预览存在', pw.locator('#nxt .stage').count() == 1)
    check('6 计时器在走', re.match(r'\d\d:\d\d', pw.inner_text('#tm')) is not None)
    ctx.close()


def item7(b, demo):
    ctx, p, _ = new_page(b, demo)
    hid = p.evaluate("[...document.querySelectorAll('#dk-deck section.s')].findIndex(s=>s.hasAttribute('data-hidden'))")
    p.evaluate(f'dk.go({hid - 1})')
    p.keyboard.press('ArrowRight')
    check('7 翻页跳过隐藏页', st(p)['index'] == hid + 1)
    p.keyboard.press('ArrowLeft')
    check('7 往回翻也跳过', st(p)['index'] == hid - 1)
    p.keyboard.press('g')
    p.locator(f'#dk-grid .dk-th[data-i="2"] .dk-eye').click(force=True)
    check('7 缩略图里隐藏一页', p.evaluate("document.querySelectorAll('#dk-deck section.s')[2].hasAttribute('data-hidden')"))
    p.keyboard.press('Escape')
    p.keyboard.press('e')
    with p.expect_download() as dl:
        p.keyboard.press('Control+s')
    saved = OUT / 'hidden-saved.html'
    dl.value.save_as(saved)
    html = saved.read_text(encoding='utf-8')
    secs = re.findall(r'<section\b[^>]*>', html)
    check('7 保存后隐藏状态保留', 'data-hidden' in secs[2] and 'data-hidden' in secs[hid])
    ctx.close()
    pdf = OUT / 'hidden.pdf'
    r = run(ROOT / 'scripts/export_pdf.py', saved, '-o', pdf)
    n = len(re.findall(rb'/Type\s*/Page(?![s\w])', pdf.read_bytes()))
    check('7 PDF 跳过隐藏页', n == len(secs) - 2, f'{n} 页；{r.stdout.strip()}')


def item8(b):
    src = OUT / 'broken-src.html'
    src.write_text("""
<section class="s" data-t="正常页" data-g="测试"><div class="stage"><div class="frame"><h2 class="title t">正常的一页</h2></div></div></section>
<section class="s" data-t="溢出页" data-g="测试"><div class="stage"><div class="frame">
  <h2 class="title t">溢出测试</h2>
  <div class="card" style="height:200px;overflow:visible"><p class="t">""" + '这是一段很长很长的文字，用来制造溢出。' * 30 + """</p></div>
</div></div></section>
<section class="s" data-t="外链页" data-g="测试"><div class="stage"><div class="frame">
  <h2 class="title t">外链测试</h2><img src="https://example.com/logo.png" style="width:200px">
</div></div></section>
<section class="s" data-t="缺字页" data-g="测试"><div class="stage"><div class="frame"><h2 class="title t">缺字测试：PLACEHOLDER</h2></div></div></section>
<section class="s" data-t="文案页" data-g="测试"><div class="stage"><div class="frame"><p class="t">收入增长 30 %,客户 46 家。TODO</p></div></div></section>
""", encoding='utf-8')
    built = deck_build(src, name='broken.html')
    html = built.read_text(encoding='utf-8').replace('PLACEHOLDER', '𰻞鱻')   # chars added after the font subset
    built.write_text(html, encoding='utf-8')
    r = run(ROOT / 'scripts/check_deck.py', built, '-o', OUT / 'broken-check', ok=False)
    rep = (OUT / 'broken-check' / 'report.md').read_text(encoding='utf-8')
    check('8 自检返回失败', r.returncode == 1)
    check('8 发现溢出', '文字溢出' in rep and '溢出页' in rep)
    check('8 发现缺字', '缺字' in rep and '𰻞' in rep)
    check('8 发现外链', 'example.com/logo.png' in rep)
    check('8 发现文案问题（半角标点 / 数字单位空格 / 禁用词）', '半角标点' in rep and '数字与单位之间有空格' in rep and 'TODO' in rep)
    check('8 正常页无问题', '### 1 · 正常页 ✓' in rep)
    check('8 生成截图与总览图', (OUT / 'broken-check' / 'overview.png').exists() and len(list((OUT / 'broken-check' / 'shots').glob('*.png'))) == 5)
    r2 = run(ROOT / 'scripts/check_deck.py', OUT / 'demo-deck-v1.html', '--no-shots', '-o', OUT / 'demo-check', ok=False)
    check('8 示例 deck 自检通过', r2.returncode == 0, r2.stdout)


def item9(b):
    if not sys.platform.startswith('win') or not Path(r'C:\Program Files\Microsoft Office').exists():
        check('9 PPTX 对比（跳过：需要 PowerPoint）', True)
        return
    run(ROOT / 'tests/make_sample_pptx.py')
    deck_dir = OUT / 'sample-deck'
    run(ROOT / 'scripts/pptx_to_html.py', ROOT / 'tests/fixtures/sample.pptx', '-o', deck_dir, '--force')
    ref = OUT / 'pptx-ref'
    subprocess.run(['powershell', '-ExecutionPolicy', 'Bypass', '-File', str(ROOT / 'tests/export_pptx_png.ps1'),
                    str(ROOT / 'tests/fixtures/sample.pptx'), str(ref)], check=True, capture_output=True)
    built = next((deck_dir / 'dist').glob('*.html'))
    r = run(ROOT / 'tests/compare_pptx.py', 'x', built, ref, OUT / 'pptx-compare')
    scores = [float(x) for x in re.findall(r'mean diff ([\d.]+)', r.stdout)]
    check('9 PPTX 逐页像素差（均值 < 10）', scores and max(scores) < 12 and sum(scores) / len(scores) < 10, r.stdout.strip().replace('\n', '; '))
    rep = (deck_dir / 'convert-report.md').read_text(encoding='utf-8')
    check('9 报告列出整页位图', '整页位图' in rep)
    html = built.read_text(encoding='utf-8')
    check('9 文字可编辑（.t）', html.count('class="e t"') >= 10)
    check('9 原稿隐藏页 → data-hidden', 'data-hidden' in html)
    check('9 演讲备注转换', '第二页的演讲备注' in html)


def item10():
    terms = [t.strip() for t in os.environ.get('HTML_DECK_PRIVATE_TERMS', '').split(',') if t.strip()]
    pf = ROOT / 'tests' / '.private-terms'
    if pf.exists():
        terms += [t.strip() for t in pf.read_text(encoding='utf-8').splitlines() if t.strip()]
    files = subprocess.run(['git', 'ls-files', '--cached', '--others', '--exclude-standard'], cwd=ROOT,
                           capture_output=True, text=True, encoding='utf-8').stdout.split()
    hits = []
    for f in files:
        p = ROOT / f
        if p.suffix.lower() in ('.png', '.jpg', '.pptx', '.pdf', '.gif', '.webp', '.ttf', '.woff2'):
            continue
        try:
            text = p.read_text(encoding='utf-8')
        except Exception:
            continue
        for t in terms:
            if t.lower() in text.lower():
                hits.append(f'{f}: {t}')
    check(f'10 仓库无敏感词（检查 {len(terms)} 个词、{len(files)} 个文件）', not hits and terms, '; '.join(hits) or '没有配置敏感词列表')


def item11(b, demo):
    ctx, p, _ = new_page(b, demo, w=390, h=844, is_mobile=True, has_touch=True)
    check('11 手机竖屏进入纵向阅读', st(p)['mobile'])
    shown = p.evaluate("[...document.querySelectorAll('#dk-deck section.s')].filter(s=>getComputedStyle(s).display!=='none').length")
    check('11 纵向列出全部可见页', shown == st(p)['visible'])
    check('11 无横向滚动', p.evaluate('document.documentElement.scrollWidth <= innerWidth + 1'))
    ctx.close()
    v1 = OUT / 'vtest'
    shutil.rmtree(v1, ignore_errors=True)
    shutil.copytree(ROOT / 'templates/starter', v1 / 'deck', dirs_exist_ok=True)
    (v1 / 'deck' / 'deck.json').write_text(json.dumps({'title': '版本测试', 'name': 'vt', 'version': 'v1'}), encoding='utf-8')
    run(ROOT / 'scripts/build_deck.py', v1 / 'deck')
    r = run(ROOT / 'scripts/build_deck.py', v1 / 'deck', ok=False)
    check('11 已有版本不覆盖', r.returncode != 0 and '已存在' in (r.stdout + r.stderr))
    run(ROOT / 'scripts/build_deck.py', v1 / 'deck', '--bump')
    check('11 --bump 生成 v2', (v1 / 'deck/dist/vt-v2.html').exists() and '"v2"' in (v1 / 'deck/deck.json').read_text(encoding='utf-8'))
    check('11 版本号写入页脚', 'v2 · ' in (v1 / 'deck/dist/vt-v2.html').read_text(encoding='utf-8'))
    for th in ('navy', 'mono'):
        out = deck_build(ROOT / 'examples/demo-deck', '--theme', th, '--no-fonts', name=f'demo-{th}.html')
        check(f'11 主题 {th} 可构建', '--accent' in out.read_text(encoding='utf-8'))
    png = OUT / 'png'
    shutil.rmtree(png, ignore_errors=True)
    run(ROOT / 'scripts/export_pdf.py', demo, '--png', '--pages', '3,A1', '-o', png)
    check('11 导出指定页 PNG', sorted(x.name for x in png.glob('*.png')) == ['03.png', 'A1.png'])


def item12(b, demo):
    # 12a) English build + UI + English copy rules
    en_src = OUT / 'en-src.html'
    en_src.write_text("""
<section class="s" data-t="Cover" data-g="Intro"><div class="stage dark"><div class="frame bottom">
  <h1 class="hero t">Revenue grew 30%, 46 factories</h1>
</div></div></section>
<section class="s" data-t="Uneditable" data-g="Intro"><div class="stage"><div class="frame">
  <h2 class="title">Missing editable class</h2>
</div></div></section>
""", encoding='utf-8')
    en_built = deck_build(en_src, '--lang', 'en', '--no-fonts', name='en-deck.html')
    ctx, p, errs = new_page(b, en_built)
    check('12 英文模式无 JS 错误且 lang=en', not errs and st(p)['lang'] == 'en')
    p.keyboard.press('g')
    check('12 英文缩略图标题', 'ALL SLIDES' in p.inner_text('#dk-grid .dk-gh'))
    p.keyboard.press('Escape')
    ctx.close()
    r_en = run(ROOT / 'scripts/check_deck.py', en_built, '--no-shots', '-o', OUT / 'en-check', ok=False)
    rep_en = (OUT / 'en-check' / 'report.md').read_text(encoding='utf-8')
    check('12 英文自检不误报中文标点且无缺字报错', r_en.returncode == 0 and '半角标点' not in rep_en, rep_en[:200])
    check('12 自检发现缺少 class="t" 的文字块', '未标可编辑' in rep_en)

    # 12b) Notes editor, dirty flag, reorder, and sync_edits round-trip
    ctx, p, _ = new_page(b, demo)
    p.keyboard.press('e')
    p.evaluate('dk.toggleNotes(true)')
    p.fill('#dk-note-in', '第一行新备注\n第二行新备注')
    check('12 备注编辑标脏并写入 aside.notes', st(p)['dirty'] and '第一行新备注' in p.inner_text('section.s.dk-on .notes'))
    first_t = p.evaluate("document.querySelectorAll('#dk-deck section.s')[0].dataset.t")
    second_t = p.evaluate("document.querySelectorAll('#dk-deck section.s')[1].dataset.t")
    p.evaluate('dk.reorder(0, 1)')
    check('12 拖拽排序 API 生效', p.evaluate("document.querySelectorAll('#dk-deck section.s')[0].dataset.t") == second_t
          and p.evaluate("document.querySelectorAll('#dk-deck section.s')[1].dataset.t") == first_t)
    # restore order so sync_edits maps cleanly
    p.evaluate('dk.reorder(1, 0)')
    with p.expect_download() as dl:
        p.keyboard.press('Control+s')
    saved_notes = OUT / 'notes-edited.html'
    dl.value.save_as(saved_notes)
    check('12 保存后清除未保存标记', not st(p)['dirty'])
    ctx.close()

    # 12c) sync_edits.py round-trip into a copied deck dir
    sync_dir = OUT / 'sync-test'
    shutil.rmtree(sync_dir, ignore_errors=True)
    shutil.copytree(ROOT / 'examples/demo-deck', sync_dir, ignore=shutil.ignore_patterns('dist'))
    run(ROOT / 'scripts/sync_edits.py', saved_notes, sync_dir)
    synced_01 = (sync_dir / 'slides/01-opening.html').read_text(encoding='utf-8')
    check('12 sync_edits 同步备注回 slides/ 并保留 %%VERSION%%', '第一行新备注' in synced_01 and '%%VERSION%%' in synced_01)

    # 12d) export_notes.py
    notes_md = OUT / 'demo-notes.md'
    run(ROOT / 'scripts/export_notes.py', demo, '-o', notes_md)
    md_txt = notes_md.read_text(encoding='utf-8')
    check('12 export_notes 导出演讲逐字稿', '## 开场' in md_txt and '### 01 · 封面' in md_txt and '### A1 · 财务假设' in md_txt)


def item13(b, demo):
    ctx, p, errs = new_page(b, demo)
    # 13a) Spotlight slide search (/)
    p.keyboard.press('/')
    check('13 / 打开搜页弹窗', p.evaluate("document.getElementById('dk-find').classList.contains('dk-on')"))
    p.fill('#dk-find-in', '财务')
    p.keyboard.press('Enter')
    check('13 搜页回车直达 A1', p.evaluate('dk.labels()[dk.state().index]') == 'A1')

    # 13b) Laser pointer (L)
    p.keyboard.press('l')
    check('13 L 开启激光笔', st(p)['laser'] and p.evaluate("document.body.classList.contains('dk-laser')"))
    p.keyboard.press('Escape')
    check('13 Esc 关闭激光笔', not st(p)['laser'])

    # 13c) Floating callout box (+ Callout) in E mode + style cycle + clean save
    p.evaluate('dk.go(0)')
    p.keyboard.press('e')
    p.click('#dk-editbar [data-a="callout"]')
    check('13 + 提示卡创建可编辑 .callout 与控制条', p.locator('section.s.dk-on .callout').count() == 1
          and p.locator('section.s.dk-on .dk-co-bar').count() == 1)
    p.click('section.s.dk-on .dk-co-bar [data-co="style"]')
    check('13 提示卡切换样式 glass -> light', p.evaluate("document.querySelector('section.s.dk-on .callout').getAttribute('data-callout')") == 'light')
    with p.expect_download() as dl:
        p.keyboard.press('Control+s')
    saved_co = OUT / 'callout-saved.html'
    dl.value.save_as(saved_co)
    co_html = re.sub(r'<(script|style)\b.*?</\1>', '', saved_co.read_text(encoding='utf-8'), flags=re.S)
    check('13 保存后保留 .callout 且无 .dk-co-bar 残留', 'class="callout noadv"' in co_html and 'dk-co-bar' not in co_html)

    # 13d) Studio Presenter View upgrades (countdown target, A+/A- zoom, blackout button)
    p.keyboard.press('e')  # exit edit
    with ctx.expect_page() as pop:
        p.keyboard.press('s')
    pw = pop.value
    pw.wait_for_selector('#cur .stage')
    fs0 = pw.evaluate("parseFloat(getComputedStyle(document.getElementById('notes')).fontSize)")
    pw.click('#za\\+')
    fs1 = pw.evaluate("parseFloat(getComputedStyle(document.getElementById('notes')).fontSize)")
    check('13 演讲者视图 A+ 放大备注字号', fs1 > fs0, f'{fs0} -> {fs1}')
    pw.select_option('#tg', '600')
    pw.wait_for_timeout(100)
    check('13 演讲者视图目标倒计时生效', pw.inner_text('#tm').startswith('09:') or pw.inner_text('#tm').startswith('10:'))
    pw.click('#pb')
    check('13 演讲者视图黑屏开关同步主窗口', p.evaluate("document.getElementById('dk-black').classList.contains('dk-on')"))
    pw.click('#pb')
    # 13e) Presenter thumbnail filmstrip jump + zh/en language toggle
    check('13 演讲者视图缩略图条显示全部页', pw.locator('#pstrip .pv-th').count() == st(p)['total'])
    pw.click('#pstrip .pv-th[data-k="5"]')
    pw.wait_for_timeout(120)
    check('13 点击演讲者缩略图跨页跳转主窗口', st(p)['index'] == 5)
    check('13 演讲者视图默认简体中文（分钟/页面导航）', '页面导航' in pw.inner_text('#pgrid') and '5 分钟' in pw.inner_text('#tg'))
    pw.click('#plang')
    pw.wait_for_selector('#pstrip .pv-th')
    check('13 演讲者视图一键切换中英文', 'Slides' in pw.inner_text('#pgrid') and '5 min' in pw.inner_text('#tg'))
    pw.click('#plang')
    pw.wait_for_selector('#pstrip .pv-th')
    check('13 演讲者视图切回简体中文', '页面导航' in pw.inner_text('#pgrid'))
    pw.click('#pgrid')
    check('13 缩略图条可折叠/展开', pw.evaluate("document.getElementById('pstrip-wrap').classList.contains('off')"))
    # 13f) Direct 1-click browser PDF download (zero print dialog, exact 16:9)
    p.keyboard.press('p')
    p.fill('#dk-wm-in', '直接下载测试')
    with p.expect_download(timeout=60000) as dl_pdf:
        p.click('#dk-dlg [data-go]')
    direct_pdf = OUT / 'direct-browser.pdf'
    dl_pdf.value.save_as(direct_pdf)
    try:
        import fitz
        dd = fitz.open(direct_pdf)
        dsizes = {(round(pg.rect.width * 4 / 3), round(pg.rect.height * 4 / 3)) for pg in dd}
        check('13 浏览器一键下载纯净 PDF（页数 + 严格 1920×1080）', len(dd) == st(p)['visible'] and dsizes == {(1920, 1080)}, f'{len(dd)} 页, {dsizes}')
        dd[0].get_pixmap(dpi=96).save(str(OUT / 'direct-pdf-p1.png'))
    except ImportError:
        check('13 浏览器一键下载纯净 PDF', direct_pdf.stat().st_size > 10000)
    check('13 无 JS 错误', not errs, str(errs))
    ctx.close()


def main():
    want = set(sys.argv[1:])
    OUT.mkdir(parents=True, exist_ok=True)
    demo = deck_build(ROOT / 'examples/demo-deck', name='demo-deck-v1.html')
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        b = launch_browser(pw)
        items = [('1', lambda: item1(b, demo)), ('2', lambda: item2(b, demo)), ('3', lambda: item3(b, demo)),
                 ('4', lambda: item4(b, demo)), ('5', lambda: item5(b)), ('6', lambda: item6(b, demo)),
                 ('7', lambda: item7(b, demo)), ('8', lambda: item8(b)), ('9', lambda: item9(b)),
                 ('10', item10), ('11', lambda: item11(b, demo)), ('12', lambda: item12(b, demo)),
                 ('13', lambda: item13(b, demo))]
        for key, fn in items:
            if want and key not in want:
                continue
            print(f'[{key}]')
            try:
                fn()
            except Exception as e:  # noqa: BLE001
                traceback.print_exc()
                check(f'{key} 运行出错', False, str(e).splitlines()[0] if str(e) else repr(e))
        b.close()
    bad = [r for r in results if not r[1]]
    print(f'\n{len(results) - len(bad)}/{len(results)} 通过')
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
