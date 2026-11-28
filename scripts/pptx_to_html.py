"""PPTX -> editable single-file HTML deck.

  python pptx_to_html.py talk.pptx                # -> talk-deck/ (deck.json, slides/, assets/) + talk-deck/dist/<name>-v1.html
  python pptx_to_html.py talk.pptx -o out-dir --title "合作方材料" --no-build

Every text box becomes an absolutely positioned, editable `.t` element; shapes, lines, pictures,
groups and simple tables are kept in place (1920×1080 canvas). What was a picture in the PPTX
stays a picture. A conversion report (convert-report.md) lists what could not be converted
exactly — charts, SmartArt, full-slide bitmaps, table styles — so you know which pages to check.
"""
from __future__ import annotations

import argparse
import colorsys
import html
import json
import posixpath
import re
import sys
import zipfile
from pathlib import Path

from lxml import etree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _deck import write  # noqa: E402

NS = {'p': 'http://schemas.openxmlformats.org/presentationml/2006/main',
      'a': 'http://schemas.openxmlformats.org/drawingml/2006/main',
      'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships',
      'p14': 'http://schemas.microsoft.com/office/powerpoint/2010/main',
      'dc': 'http://purl.org/dc/elements/1.1/',
      'cp': 'http://schemas.openxmlformats.org/package/2006/metadata/core-properties'}
RID = '{%s}id' % NS['r']
REMBED = '{%s}embed' % NS['r']
ALIGN = {'l': 'left', 'ctr': 'center', 'r': 'right', 'just': 'justify', 'dist': 'justify'}
JUST = {'t': 'flex-start', 'ctr': 'center', 'b': 'flex-end'}
SAFE_LATIN = {'arial', 'helvetica', 'helvetica neue', 'times new roman', 'georgia', 'courier new', 'verdana', 'calibri'}
TITLE_TYPES = {'title', 'ctrTitle'}


def q(el, path):
    return None if el is None else el.find(path, NS)


def qa(el, path):
    return [] if el is None else el.findall(path, NS)


def f1(v: float) -> str:
    return f'{v:.1f}'.rstrip('0').rstrip('.')


def local(el) -> str:
    return etree.QName(el).localname


# ---------------------------------------------------------------- colour
def _hex2rgb(h):
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def _rgb2hex(r, g, b):
    return '#%02X%02X%02X' % tuple(max(0, min(255, round(c * 255))) for c in (r, g, b))


def _mods(hexv: str, el) -> tuple[str, float]:
    r, g, b = _hex2rgb(hexv)
    alpha = 1.0
    for m in el:
        n, v = local(m), int(m.get('val', '0')) / 100000
        if n == 'alpha':
            alpha = v
        elif n in ('lumMod', 'lumOff'):
            h, l, s = colorsys.rgb_to_hls(r, g, b)
            l = l * v if n == 'lumMod' else l + v
            r, g, b = colorsys.hls_to_rgb(h, max(0, min(1, l)), s)
        elif n == 'tint':
            r, g, b = (c + (1 - c) * (1 - v) for c in (r, g, b))
        elif n == 'shade':
            r, g, b = (c * v for c in (r, g, b))
    return _rgb2hex(r, g, b), alpha


def css_color(c) -> str:
    h, a = c
    if a >= 0.999:
        return h
    r, g, b = (int(h[i:i + 2], 16) for i in (1, 3, 5))
    return f'rgba({r},{g},{b},{a:.3f})'


# ---------------------------------------------------------------- package
class Package:
    def __init__(self, path: Path):
        self.z = zipfile.ZipFile(path)
        self._xml_cache = {}
        self.names = set(self.z.namelist())
        pres = self.xml('ppt/presentation.xml')
        sz = q(pres, 'p:sldSz')
        self.cx, self.cy = int(sz.get('cx')), int(sz.get('cy'))
        self.E = self.cx / 1920.0               # EMU per px
        self.H = self.cy / self.E               # canvas height in px
        self.ptpx = 1920.0 / (self.cx / 12700)  # px per pt
        prel = self.rels('ppt/presentation.xml')
        self.slides, self.slide_ids = [], []
        for s in qa(pres, 'p:sldIdLst/p:sldId'):
            self.slides.append(prel[s.get(RID)])
            self.slide_ids.append(s.get('id'))
        self.sections = {}
        for sec in pres.iter('{%s}section' % NS['p14']):
            for sid in sec.iter('{%s}sldId' % NS['p14']):
                self.sections[sid.get('id')] = sec.get('name')
        self.default_style = q(pres, 'p:defaultTextStyle')

    def xml(self, part):
        if part not in self._xml_cache:
            self._xml_cache[part] = etree.fromstring(self.z.read(part))
        return self._xml_cache[part]

    def rels(self, part) -> dict:
        d, b = posixpath.split(part)
        rp = f'{d}/_rels/{b}.rels'
        if rp not in self.names:
            return {}
        out = {}
        for r in etree.fromstring(self.z.read(rp)):
            if r.get('TargetMode') == 'External':
                out[r.get('Id')] = 'external:' + r.get('Target')
            else:
                out[r.get('Id')] = posixpath.normpath(posixpath.join(d, r.get('Target')))
        return out

    def rel_of_type(self, part, kind):
        d, b = posixpath.split(part)
        rp = f'{d}/_rels/{b}.rels'
        if rp not in self.names:
            return None
        for r in etree.fromstring(self.z.read(rp)):
            if r.get('Type', '').endswith('/' + kind):
                return posixpath.normpath(posixpath.join(d, r.get('Target')))
        return None

    def title(self):
        if 'docProps/core.xml' in self.names:
            t = q(etree.fromstring(self.z.read('docProps/core.xml')), 'dc:title')
            if t is not None and (t.text or '').strip():
                return t.text.strip()
        return None


# ---------------------------------------------------------------- slide context (inheritance)
class Ctx:
    def __init__(self, pkg: Package, slide_part: str):
        self.pkg = pkg
        self.part = slide_part
        self.root = pkg.xml(slide_part)
        self.rmap = pkg.rels(slide_part)
        self.layout = pkg.rel_of_type(slide_part, 'slideLayout')
        self.master = pkg.rel_of_type(self.layout, 'slideMaster') if self.layout else None
        self.lroot = pkg.xml(self.layout) if self.layout else None
        self.mroot = pkg.xml(self.master) if self.master else None
        self.theme = pkg.rel_of_type(self.master, 'theme') if self.master else None
        self.scheme = {}
        if self.theme:
            cs = q(pkg.xml(self.theme), 'a:themeElements/a:clrScheme')
            for c in (cs if cs is not None else []):
                v = q(c, 'a:srgbClr')
                s = q(c, 'a:sysClr')
                self.scheme[local(c)] = (v.get('val') if v is not None else (s.get('lastClr') if s is not None else '000000'))
        self.clrmap = {}
        cm = q(self.mroot, 'p:clrMap')
        if cm is not None:
            self.clrmap = dict(cm.attrib)
        ov = q(self.lroot, 'p:clrMapOvr/a:overrideClrMapping')
        if ov is not None:
            self.clrmap.update(ov.attrib)
        self.notes_part = pkg.rel_of_type(slide_part, 'notesSlide')

    def color(self, el):
        """el = element containing a colour child (solidFill, outerShdw, ...)."""
        if el is None:
            return None
        for c in el:
            n = local(c)
            if n == 'srgbClr':
                return _mods(c.get('val'), c)
            if n == 'schemeClr':
                name = c.get('val')
                name = self.clrmap.get(name, name)
                return _mods(self.scheme.get(name, '000000'), c)
            if n == 'sysClr':
                return _mods(c.get('lastClr', '000000'), c)
            if n == 'prstClr':
                return _mods({'black': '000000', 'white': 'FFFFFF', 'red': 'FF0000'}.get(c.get('val'), '000000'), c)
        return None

    def ph_match(self, sp):
        ph = q(sp, './/p:nvPr/p:ph')
        if ph is None:
            return None, []
        typ, idx = ph.get('type', 'body' if ph.get('idx') else 'obj'), ph.get('idx')
        out = []
        for root in (self.lroot, self.mroot):
            if root is None:
                continue
            best = None
            for c in root.iter('{%s}sp' % NS['p']):
                cp = q(c, './/p:nvPr/p:ph')
                if cp is None:
                    continue
                ctype = cp.get('type', 'body' if cp.get('idx') else 'obj')
                if root is self.lroot and idx is not None and cp.get('idx') == idx:
                    best = c
                    break
                norm = {'ctrTitle': 'title', 'subTitle': 'body', 'obj': 'body'}
                if norm.get(ctype, ctype) == norm.get(typ, typ) and best is None:
                    best = c
            if best is not None:
                out.append(best)
        return typ, out

    def style_chain(self, sp, lvl: int, ph_type, ph_srcs):
        """List of lvlNpPr elements from most to least specific."""
        tag = f'a:lvl{lvl + 1}pPr'
        chain = [q(sp, f'p:txBody/a:lstStyle/{tag}')]
        for s in ph_srcs:
            chain.append(q(s, f'p:txBody/a:lstStyle/{tag}'))
        if self.mroot is not None:
            ts = q(self.mroot, 'p:txStyles')
            if ph_type in TITLE_TYPES:
                chain.append(q(ts, f'p:titleStyle/{tag}'))
            elif ph_type is not None:
                chain.append(q(ts, f'p:bodyStyle/{tag}'))
            else:
                chain.append(q(ts, f'p:otherStyle/{tag}'))
        chain.append(q(self.pkg.default_style, tag))
        return [c for c in chain if c is not None]


# ---------------------------------------------------------------- converter
class Converter:
    def __init__(self, pkg: Package, assets: Path):
        self.pkg = pkg
        self.assets = assets
        self.media_map = {}
        self.report = []

    def media(self, part: str) -> str:
        if part in self.media_map:
            return self.media_map[part]
        name = posixpath.basename(part)
        dst = self.assets / name
        n = 1
        while dst.exists() and dst.read_bytes() != self.pkg.z.read(part):
            dst = self.assets / f'{Path(name).stem}-{n}{Path(name).suffix}'
            n += 1
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(self.pkg.z.read(part))
        self.media_map[part] = '../assets/' + dst.name
        return self.media_map[part]

    def px(self, emu) -> float:
        return int(emu) / self.pkg.E

    # ---- geometry
    def xfrm(self, el, ph_srcs=()):
        x = q(el, 'p:spPr/a:xfrm') if local(el) != 'graphicFrame' else q(el, 'p:xfrm')
        if x is None and local(el) == 'pic':
            x = q(el, 'p:spPr/a:xfrm')
        if (x is None or q(x, 'a:off') is None):
            for s in ph_srcs:
                x = q(s, 'p:spPr/a:xfrm')
                if x is not None and q(x, 'a:off') is not None:
                    break
        if x is None or q(x, 'a:off') is None:
            return None
        off, ext = q(x, 'a:off'), q(x, 'a:ext')
        return ([int(off.get('x')), int(off.get('y')), int(ext.get('cx')), int(ext.get('cy'))],
                int(x.get('rot', 0)) / 60000.0, x.get('flipH') == '1', x.get('flipV') == '1')

    # ---- text
    def text_html(self, ctx: Ctx, sp, tx, ph_type, ph_srcs, scale=1.0, lnred=0.0):
        paras = []
        any_text = False
        for p in qa(tx, 'a:p'):
            ppr = q(p, 'a:pPr')
            lvl = int(ppr.get('lvl', 0)) if ppr is not None else 0
            chain = ([ppr] if ppr is not None else []) + ctx.style_chain(sp, lvl, ph_type, ph_srcs)

            def first(getter):
                for c in chain:
                    v = getter(c)
                    if v is not None:
                        return v
                return None
            algn = first(lambda c: c.get('algn'))
            st = [f"text-align:{ALIGN.get(algn or 'l', 'left')}"]
            pct_margins = []
            ls = first(lambda c: q(c, 'a:lnSpc'))
            if ls is not None:
                pts, pct = q(ls, 'a:spcPts'), q(ls, 'a:spcPct')
                if pts is not None:
                    st.append(f"line-height:{f1(int(pts.get('val')) / 100 * self.pkg.ptpx * scale)}px")
                elif pct is not None:
                    st.append(f"line-height:{max(0.6, int(pct.get('val')) / 100000 - lnred) * 1.2:.3f}")
            for key, prop in (('a:spcBef', 'margin-top'), ('a:spcAft', 'margin-bottom')):
                sp_ = first(lambda c, key=key: q(c, key))
                if sp_ is not None and q(sp_, 'a:spcPts') is not None:
                    v = int(q(sp_, 'a:spcPts').get('val')) / 100 * self.pkg.ptpx * scale
                    if v:
                        st.append(f'{prop}:{f1(v)}px')
                elif sp_ is not None and q(sp_, 'a:spcPct') is not None:
                    pct_margins.append((prop, int(q(sp_, 'a:spcPct').get('val')) / 100000))
            marL = first(lambda c: c.get('marL'))
            indent = first(lambda c: c.get('indent'))
            bullet = ''
            if not (ppr is not None and q(ppr, 'a:buNone') is not None):
                bc = first(lambda c: q(c, 'a:buChar') if q(c, 'a:buNone') is None else False)
                if bc is not None and bc is not False:
                    bullet = bc.get('char', '•')
                elif first(lambda c: q(c, 'a:buAutoNum') if q(c, 'a:buNone') is None else False) not in (None, False):
                    bullet = '•'
            if marL and int(marL):
                st.append(f'padding-left:{f1(self.px(marL))}px')
            if indent and int(indent):
                st.append(f'text-indent:{f1(self.px(indent))}px')
            dr = [q(c, 'a:defRPr') for c in chain]
            dr = [d for d in dr if d is not None]

            def rdef(getter, rpr=None):
                for d in ([rpr] if rpr is not None else []) + dr:
                    v = getter(d)
                    if v is not None:
                        return v
                return None
            runs = []
            first_sz = None
            end_sz = None
            for r in p:
                n = local(r)
                if n in ('r', 'fld'):
                    rp = q(r, 'a:rPr')
                    t = (q(r, 'a:t').text if q(r, 'a:t') is not None else '') or ''
                    if t.strip():
                        any_text = True
                    s = []
                    sz = rdef(lambda d: d.get('sz'), rp)
                    if first_sz is None:
                        first_sz = sz
                    if sz:
                        s.append(f"font-size:{f1(int(sz) / 100 * self.pkg.ptpx * scale)}px")
                    b = rdef(lambda d: d.get('b'), rp)
                    if b in ('1', 'true'):
                        s.append('font-weight:700')
                    if rdef(lambda d: d.get('i'), rp) in ('1', 'true'):
                        s.append('font-style:italic')
                    u = rp.get('u') if rp is not None else None
                    if u and u != 'none':
                        s.append('text-decoration:underline;text-underline-offset:3px')
                    if rp is not None and rp.get('strike') not in (None, 'noStrike'):
                        s.append('text-decoration:line-through')
                    spc = rdef(lambda d: d.get('spc'), rp)
                    if spc and int(spc):
                        s.append(f"letter-spacing:{f1(int(spc) / 100 * self.pkg.ptpx * scale)}px")
                    col = rdef(lambda d: ctx.color(q(d, 'a:solidFill')), rp)
                    if col:
                        s.append('color:' + css_color(col))
                    lat = rdef(lambda d: (q(d, 'a:latin').get('typeface') if q(d, 'a:latin') is not None else None), rp)
                    if lat and lat.lower() in SAFE_LATIN:
                        s.append(f"font-family:'{lat}',var(--font)")
                    if rp is not None and rp.get('baseline') and int(rp.get('baseline')) > 0:
                        s.append('vertical-align:super;font-size:.6em')
                    elif rp is not None and rp.get('baseline') and int(rp.get('baseline')) < 0:
                        s.append('vertical-align:sub;font-size:.6em')
                    te = html.escape(t)
                    runs.append(f'<span style="{";".join(s)}">{te}</span>' if s else te)
                elif n == 'br':
                    runs.append('<br>')
                elif n == 'endParaRPr':
                    end_sz = r.get('sz')
            inner = ''.join(runs)
            if not inner.strip():
                es = end_sz or rdef(lambda d: d.get('sz')) or 1800
                inner = f'<span style="font-size:{f1(int(es) / 100 * self.pkg.ptpx * scale)}px">&#8203;</span>'
            elif bullet:
                bsz = f"font-size:{f1(int(first_sz) / 100 * self.pkg.ptpx * scale)}px;" if first_sz else ''
                ind = -self.px(indent) if indent and int(indent) < 0 else None
                bw = f'display:inline-block;width:{f1(ind)}px;text-indent:0;' if ind else ''
                inner = f'<span style="{bw}{bsz}">{html.escape(bullet)}</span>' + ('' if ind else '&nbsp;') + inner
            msz = first_sz or end_sz or rdef(lambda d: d.get('sz')) or 1800
            for prop, pc in pct_margins:
                if pc and paras:
                    st.append(f'{prop}:{f1(pc * int(msz) / 100 * self.pkg.ptpx * scale)}px')
            paras.append(f'<p style="{";".join(st)}">{inner}</p>')
        return ''.join(paras), any_text

    # ---- elements
    def element(self, ctx: Ctx, el, tf, out: list, idx_ref: list):
        tag = local(el)
        if tag == 'grpSp':
            g = q(el, 'p:grpSpPr/a:xfrm')
            if g is None or q(g, 'a:off') is None:
                for c in el:
                    self.element(ctx, c, tf, out, idx_ref)
                return
            off, ext, co, ce = q(g, 'a:off'), q(g, 'a:ext'), q(g, 'a:chOff'), q(g, 'a:chExt')
            ox, oy, cx, cy = int(off.get('x')), int(off.get('y')), int(ext.get('cx')), int(ext.get('cy'))
            hx, hy = int(co.get('x')), int(co.get('y'))
            hcx, hcy = int(ce.get('cx')) or 1, int(ce.get('cy')) or 1
            sx, sy = cx / hcx, cy / hcy

            def ntf(b, tf=tf, ox=ox, oy=oy, hx=hx, hy=hy, sx=sx, sy=sy):
                x, y, w, h = b
                return tf([ox + (x - hx) * sx, oy + (y - hy) * sy, w * sx, h * sy])
            for c in el:
                self.element(ctx, c, ntf, out, idx_ref)
            return
        if tag == 'AlternateContent':
            ch = q(el, '{http://schemas.openxmlformats.org/markup-compatibility/2006}Fallback')
            for c in (ch if ch is not None else []):
                self.element(ctx, c, tf, out, idx_ref)
            return
        if tag not in ('sp', 'pic', 'cxnSp', 'graphicFrame'):
            return
        ph_type, ph_srcs = ctx.ph_match(el) if tag == 'sp' else (None, [])
        g = self.xfrm(el, ph_srcs)
        if g is None:
            return
        box, rot, flipH, flipV = g
        x, y, w, h = [v / self.pkg.E for v in tf(box)]
        name = (q(el, './/p:cNvPr').get('name') if q(el, './/p:cNvPr') is not None else '') or ''
        n = idx_ref[0]
        idx_ref[0] += 1
        geo = f'left:{f1(x)}px;top:{f1(y)}px;width:{f1(w)}px;height:{f1(h)}px'
        if rot:
            geo += f';transform:rotate({f1(rot)}deg)'
        if tag == 'pic':
            blip = q(el, './/a:blip')
            rid = blip.get(REMBED) if blip is not None else None
            target = ctx.rmap.get(rid)
            if not target or target.startswith('external:'):
                self.report.append(('外链或缺失图片', name))
                return
            src = self.media(target)
            if w * h >= 0.8 * 1920 * self.pkg.H:
                self.report.append(('整页位图', f'{name}（{round(w)}×{round(h)}）：图里的文字和图形无法编辑'))
            sr = q(el, './/a:srcRect')
            if sr is not None and any(sr.get(k) for k in 'ltrb'):
                l, t, r, b = (int(sr.get(k, 0)) / 100000 for k in 'ltrb')
                iw, ih = w / max(0.01, 1 - l - r), h / max(0.01, 1 - t - b)
                out.append(f'<div class="e" data-n="{n}" style="{geo};overflow:hidden"><img alt="" src="{src}" '
                           f'style="position:absolute;left:{f1(-l * iw)}px;top:{f1(-t * ih)}px;width:{f1(iw)}px;height:{f1(ih)}px;max-width:none"></div>')
            else:
                out.append(f'<img class="e" data-n="{n}" alt="" src="{src}" style="{geo}">')
            return
        if tag == 'graphicFrame':
            gd = q(el, 'a:graphic/a:graphicData')
            uri = gd.get('uri', '') if gd is not None else ''
            tbl = q(gd, 'a:tbl')
            if tbl is not None:
                out.append(self.table(ctx, tbl, n, geo))
                return
            kind = '图表' if 'chart' in uri else 'SmartArt' if 'diagram' in uri else '嵌入对象'
            self.report.append((f'{kind}未转换', f'{name}：已用占位框代替，请截图替换或让 AI 重画'))
            out.append(f'<div class="e t" data-n="{n}" style="{geo};border:2px dashed #C9954C;align-items:center;justify-content:center;color:#A8772F;font-size:20px">'
                       f'<p>［{kind}：{html.escape(name)}］</p></div>')
            return
        sppr = q(el, 'p:spPr')
        stl = q(el, 'p:style')
        geom = q(sppr, 'a:prstGeom')
        prst = geom.get('prst') if geom is not None else ('rect' if q(sppr, 'a:custGeom') is None else 'cust')
        line = None
        ln = q(sppr, 'a:ln')
        if ln is not None and q(ln, 'a:noFill') is None:
            lc = ctx.color(q(ln, 'a:solidFill'))
            if lc is None and q(ln, 'a:solidFill') is None and stl is not None and q(stl, 'a:lnRef') is not None and int(q(stl, 'a:lnRef').get('idx', 0)):
                lc = ctx.color(q(stl, 'a:lnRef'))
            if lc:
                d = q(ln, 'a:prstDash')
                line = {'w': max(int(ln.get('w', 12700)) / self.pkg.E, .5), 'c': lc, 'dash': d.get('val') if d is not None else 'solid'}
        elif ln is None and stl is not None and q(stl, 'a:lnRef') is not None and int(q(stl, 'a:lnRef').get('idx', 0)) and tag == 'cxnSp':
            lc = ctx.color(q(stl, 'a:lnRef'))
            if lc:
                line = {'w': 1.5, 'c': lc, 'dash': 'solid'}
        if prst in ('line', 'straightConnector1') or tag == 'cxnSp':
            if not line:
                return
            x1, y1, x2, y2 = x, y, x + w, y + h
            if flipH:
                x1, x2 = x2, x1
            if flipV:
                y1, y2 = y2, y1
            lw = line['w']
            mx, my = min(x1, x2) - lw, min(y1, y2) - lw
            dash = ' stroke-dasharray="%s"' % f1(lw * 3) if line['dash'] != 'solid' else ''
            out.append(f'<svg class="e" data-n="{n}" style="left:{f1(mx)}px;top:{f1(my)}px;width:{f1(abs(x2 - x1) + 2 * lw)}px;height:{f1(abs(y2 - y1) + 2 * lw)}px;overflow:visible">'
                       f'<line x1="{f1(x1 - mx)}" y1="{f1(y1 - my)}" x2="{f1(x2 - mx)}" y2="{f1(y2 - my)}" stroke="{css_color(line["c"])}" stroke-width="{f1(lw)}"{dash}/></svg>')
            return
        fill = None
        if q(sppr, 'a:noFill') is None:
            fill = ctx.color(q(sppr, 'a:solidFill'))
            gf = q(sppr, 'a:gradFill')
            if fill is None and gf is not None:
                stops = qa(gf, 'a:gsLst/a:gs')
                cols = [(int(s.get('pos', 0)) / 1000, ctx.color(s)) for s in stops]
                cols = [(p_, c) for p_, c in cols if c]
                if cols:
                    lin = q(gf, 'a:lin')
                    ang = int(lin.get('ang', 0)) / 60000 + 90 if lin is not None else 180
                    fill = ('grad', f"linear-gradient({f1(ang)}deg,{','.join(f'{css_color(c)} {f1(p_)}%' for p_, c in cols)})")
            if fill is None and q(sppr, 'a:solidFill') is None and gf is None and stl is not None and q(stl, 'a:fillRef') is not None \
                    and int(q(stl, 'a:fillRef').get('idx', 0)) and q(sppr, 'a:blipFill') is None:
                fill = ctx.color(q(stl, 'a:fillRef'))
        st = [geo]
        if fill:
            st.append('background:' + (fill[1] if fill[0] == 'grad' else css_color(fill)))
        bf = q(sppr, 'a:blipFill')
        if bf is not None and q(bf, 'a:blip') is not None:
            t = ctx.rmap.get(q(bf, 'a:blip').get(REMBED))
            if t and not t.startswith('external:'):
                st.append(f"background:url({self.media(t)}) center/cover no-repeat")
        inset_at = len(st)
        if line:
            st.append(f"box-shadow:inset 0 0 0 {f1(line['w'])}px {css_color(line['c'])}" if line['dash'] == 'solid'
                      else f"border:{f1(line['w'])}px dashed {css_color(line['c'])}")
        if prst == 'ellipse':
            st.append('border-radius:50%')
        elif prst == 'roundRect':
            gd = q(geom, 'a:avLst/a:gd')
            adj = int(gd.get('fmla').split()[1]) if gd is not None else 16667
            st.append(f'border-radius:{f1(adj / 100000 * min(w, h))}px')
        elif prst not in ('rect', 'cust', 'textBox') and (fill or line):
            self.report.append(('形状近似', f'{name}：{prst} 按矩形绘制'))
        sh = q(sppr, 'a:effectLst/a:outerShdw')
        if sh is not None:
            c = ctx.color(sh) or ('#000000', .3)
            shadow = f"0 {f1(int(sh.get('dist', 0)) / self.pkg.E)}px {f1(int(sh.get('blurRad', 0)) / self.pkg.E)}px {css_color(c)}"
            if line and line['dash'] == 'solid':
                del st[inset_at]
                st.append(f"box-shadow:inset 0 0 0 {f1(line['w'])}px {css_color(line['c'])},{shadow}")
            else:
                st.append('box-shadow:' + shadow)
        tx = q(el, 'p:txBody')
        inner, has_text = '', False
        cls = 'e'
        if tx is not None:
            body = q(tx, 'a:bodyPr')
            bodies = [body] + [q(s, 'p:txBody/a:bodyPr') for s in ph_srcs]
            bodies = [b for b in bodies if b is not None]

            def battr(k, d=None):
                for b in bodies:
                    if b.get(k) is not None:
                        return b.get(k)
                return d
            scale, lnred = 1.0, 0.0
            na = q(body, 'a:normAutofit') if body is not None else None
            if na is not None:
                scale = int(na.get('fontScale', 100000)) / 100000
                lnred = int(na.get('lnSpcReduction', 0)) / 100000
            inner, has_text = self.text_html(ctx, el, tx, ph_type, ph_srcs, scale, lnred)
            if has_text:
                cls += ' t'
                ins = [int(battr(k, d)) / self.pkg.E for k, d in (('tIns', 45720), ('rIns', 91440), ('bIns', 45720), ('lIns', 91440))]
                st.append(f"justify-content:{JUST.get(battr('anchor', 't'), 'flex-start')}")
                st.append('padding:' + ' '.join(f1(v) + 'px' for v in ins))
                if battr('wrap') == 'none':
                    st.append('white-space:nowrap')
                if battr('vert') in ('vert', 'eaVert'):
                    st.append('writing-mode:vertical-rl')
            else:
                inner = ''
        if not (fill or line or has_text or bf is not None):
            return
        out.append(f'<div class="{cls}" data-n="{n}" style="{";".join(st)}">{inner}</div>')

    def table(self, ctx, tbl, n, geo):
        cols = [int(g.get('w')) / self.pkg.E for g in qa(tbl, 'a:tblGrid/a:gridCol')]
        tpr = q(tbl, 'a:tblPr')
        styled = tpr is not None and q(tpr, 'a:tableStyleId') is not None
        if styled:
            self.report.append(('表格样式', '表格套用了 PowerPoint 表格样式，已按“中度样式 2”近似还原（表头强调色、隔行浅色），请核对颜色'))
            acc = '#' + ctx.scheme.get('accent1', '4472C4')
            first_row = tpr.get('firstRow') == '1'
            band = tpr.get('bandRow') == '1'
            light = {t: _mods(acc[1:], etree.fromstring(f'<x><tint val="{t}"/></x>'))[0] for t in (12500, 27000)}
        rows = []
        for ri, tr in enumerate(qa(tbl, 'a:tr')):
            cells = []
            for tc in qa(tr, 'a:tc'):
                if tc.get('hMerge') == '1' or tc.get('vMerge') == '1':
                    continue
                pr = q(tc, 'a:tcPr')
                hdr = styled and first_row and ri == 0
                s = []
                if styled and (pr is None or q(pr, 'a:solidFill') is None):
                    if hdr:
                        s.append(f'background:{acc}')
                    else:
                        dr_ = ri - (1 if first_row else 0)
                        s.append(f"background:{light[27000] if band and dr_ % 2 == 0 else light[12500]}")
                    s.append('border:1.5px solid #FFFFFF')
                s += ['vertical-align:' + {'ctr': 'middle', 'b': 'bottom'}.get(pr.get('anchor') if pr is not None else 't', 'top')]
                if pr is not None:
                    c = ctx.color(q(pr, 'a:solidFill'))
                    if c:
                        s.append('background:' + css_color(c))
                    for side, key in (('left', 'a:lnL'), ('right', 'a:lnR'), ('top', 'a:lnT'), ('bottom', 'a:lnB')):
                        lnx = q(pr, key)
                        if lnx is not None and q(lnx, 'a:noFill') is None:
                            lc = ctx.color(q(lnx, 'a:solidFill'))
                            if lc:
                                s.append(f"border-{side}:{f1(max(int(lnx.get('w', 12700)) / self.pkg.E, .5))}px solid {css_color(lc)}")
                    pads = [int(pr.get(k, d)) / self.pkg.E for k, d in (('marT', 45720), ('marR', 91440), ('marB', 45720), ('marL', 91440))]
                else:
                    pads = [45720 / self.pkg.E, 91440 / self.pkg.E, 45720 / self.pkg.E, 91440 / self.pkg.E]
                s.append('padding:' + ' '.join(f1(v) + 'px' for v in pads))
                txb = q(tc, 'a:txBody')
                inner, _ = self.text_html(ctx, tc, txb, None, []) if txb is not None else ('', False)
                span = ''.join(f' {a}="{tc.get(k)}"' for k, a in (('gridSpan', 'colspan'), ('rowSpan', 'rowspan')) if tc.get(k))
                cells.append(f'<td{span}{" class=\"pt-h\"" if hdr else ""} style="{";".join(s)}"><div class="t">{inner}</div></td>')
            rows.append(f'<tr style="height:{f1(int(tr.get("h", 0)) / self.pkg.E)}px">{"".join(cells)}</tr>')
        cg = ''.join(f'<col style="width:{f1(c)}px">' for c in cols)
        return (f'<div class="e" data-n="{n}" style="{geo}"><table style="width:100%;border-collapse:collapse;table-layout:fixed;font-size:16px;line-height:1.2">'
                f'<colgroup>{cg}</colgroup>{"".join(rows)}</table></div>')

    def background(self, ctx: Ctx) -> str:
        for root in (ctx.root, ctx.lroot, ctx.mroot):
            bg = q(root, 'p:cSld/p:bg')
            if bg is None:
                continue
            pr = q(bg, 'p:bgPr')
            if pr is not None:
                c = ctx.color(q(pr, 'a:solidFill'))
                if c:
                    return 'background:' + css_color(c)
                bf = q(pr, 'a:blipFill/a:blip')
                if bf is not None:
                    rm = ctx.pkg.rels(ctx.part if root is ctx.root else ctx.layout if root is ctx.lroot else ctx.master)
                    t = rm.get(bf.get(REMBED))
                    if t and not t.startswith('external:'):
                        return f'background:url({self.media(t)}) center/cover no-repeat'
            ref = q(bg, 'p:bgRef')
            if ref is not None:
                c = ctx.color(ref)
                if c:
                    return 'background:' + css_color(c)
        lt1 = ctx.scheme.get(ctx.clrmap.get('bg1', 'lt1'), 'FFFFFF')
        return f'background:#{lt1}'

    def notes(self, ctx: Ctx) -> str:
        if not ctx.notes_part:
            return ''
        root = self.pkg.xml(ctx.notes_part)
        for sp in root.iter('{%s}sp' % NS['p']):
            ph = q(sp, './/p:nvPr/p:ph')
            if ph is not None and ph.get('type') == 'body':
                ps = [''.join(t.text or '' for t in p.iter('{%s}t' % NS['a'])) for p in qa(q(sp, 'p:txBody'), 'a:p')]
                ps = [html.escape(x) for x in ps if x.strip()]
                if ps:
                    return '<aside class="notes">' + ''.join(f'<p>{x}</p>' for x in ps) + '</aside>'
        return ''

    def slide_title(self, ctx: Ctx, k: int) -> str:
        best = None
        for sp in ctx.root.iter('{%s}sp' % NS['p']):
            ph = q(sp, './/p:nvPr/p:ph')
            txt = ''.join(t.text or '' for t in sp.iter('{%s}t' % NS['a'])).strip()
            if ph is not None and ph.get('type') in TITLE_TYPES and txt:
                return txt[:40]
            if txt and best is None:
                best = txt[:40]
        return best or f'第 {k + 1} 页'

    def slide(self, k: int, part: str, sid: str):
        ctx = Ctx(self.pkg, part)
        out: list[str] = []
        before = len(self.report)
        tree = q(ctx.root, 'p:cSld/p:spTree')
        idx_ref = [0]
        for el in tree:
            self.element(ctx, el, lambda b: b, out, idx_ref)
        issues = self.report[before:]
        del self.report[before:]
        title = self.slide_title(ctx, k)
        group = self.pkg.sections.get(sid) or '正文'
        hidden = ' data-hidden' if ctx.root.get('show') == '0' else ''
        h = self.pkg.H
        stage_style = self.background(ctx) + ('' if abs(h - 1080) < 1 else f';height:{f1(h)}px')
        sec = (f'<section class="s" data-t="{html.escape(title)}" data-g="{html.escape(group)}"{hidden}>\n'
               f'<div class="stage" style="{stage_style}">\n' + '\n'.join(out) + '\n' + self.notes(ctx) + '\n</div>\n</section>\n')
        return sec, title, issues


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('pptx')
    ap.add_argument('-o', '--out', help='output deck folder (default: <name>-deck/)')
    ap.add_argument('--title')
    ap.add_argument('--theme', default='forest')
    ap.add_argument('--no-build', action='store_true', help='only write the deck folder')
    ap.add_argument('--force', action='store_true')
    a = ap.parse_args()

    src = Path(a.pptx).resolve()
    out = Path(a.out).resolve() if a.out else src.with_name(src.stem + '-deck')
    if out.exists() and any(out.iterdir()) and not a.force:
        raise SystemExit(f'{out} 已存在。换一个 -o 目录，或加 --force 覆盖。')
    pkg = Package(src)
    if abs(pkg.H - 1080) > 1:
        print(f'  ! 原稿不是 16:9（换算后高度 {pkg.H:.0f}px），画布按 1920 宽等比换算')
    conv = Converter(pkg, out / 'assets')
    slides_dir = out / 'slides'
    if slides_dir.exists():
        for old in slides_dir.glob('*.html'):
            old.unlink()
    rep = [f'# PPTX 转换报告：{src.name}', '', f'- 共 {len(pkg.slides)} 页；画布 1920×{pkg.H:.0f}px（1pt = {pkg.ptpx:.2f}px）',
           '- 文字已全部转为可编辑文本框（编辑模式 E 可直接改）。原稿里本来就是图片的部分仍是图片。', '']
    problems = 0
    for k, (part, sid) in enumerate(zip(pkg.slides, pkg.slide_ids)):
        sec, title, issues = conv.slide(k, part, sid)
        write(slides_dir / f'{k + 1:02d}.html', sec)
        if issues:
            problems += 1
            rep.append(f'## 第 {k + 1} 页 · {title}')
            seen = set()
            for kind, msg in issues:
                if (kind, msg) not in seen:
                    seen.add((kind, msg))
                    rep.append(f'- **{kind}**：{msg}')
            rep.append('')
    if not problems:
        rep.append('所有页面都已完整转换。')
    full = [l for l in rep if '整页位图' in l]
    rep.insert(3, f'- 含整页位图：{len(full)} 处（这些页上的图形不能移动，只有其他文字可改）')
    title = a.title or pkg.title() or src.stem
    write(out / 'deck.json', json.dumps({'title': title, 'name': re.sub(r'[\\/:*?"<>|\s]+', '-', src.stem), 'version': 'v1',
                                         'date': 'auto', 'theme': a.theme, 'output': 'dist', 'source': src.name},
                                        ensure_ascii=False, indent=2) + '\n')
    write(out / 'convert-report.md', '\n'.join(rep) + '\n')
    print(f'✓ {len(pkg.slides)} 页 → {out}（报告：convert-report.md）')
    if not a.no_build:
        import build_deck
        ns = argparse.Namespace(src=str(out), out=None, title=None, version=None, date=None, bump=False, theme=None,
                                lang=None, readonly=False, watermark=None, common_chars=False, font=None, no_fonts=False, force=True)
        build_deck.build(ns)


if __name__ == '__main__':
    main()
