"""Generate tests/fixtures/sample.pptx: a neutral PPTX that exercises the converter
(placeholders with inherited styles, text boxes, shapes, lines, pictures, groups, a table,
a full-slide bitmap, a hidden slide and speaker notes)."""
from pathlib import Path

from PIL import Image, ImageDraw
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

OUT = Path(__file__).parent / 'fixtures'
OUT.mkdir(exist_ok=True)
GREEN, GOLD, INK, PAPER = RGBColor(0x1F, 0x5E, 0x55), RGBColor(0xB7, 0x85, 0x3F), RGBColor(0x16, 0x39, 0x36), RGBColor(0xF5, 0xF4, 0xEE)


def png(path, w, h, full=False):
    im = Image.new('RGB', (w, h), (230, 236, 232))
    d = ImageDraw.Draw(im)
    for y in range(h):
        d.line([(0, y), (w, y)], fill=(31 + y * 60 // h, 94 + y * 40 // h, 85 + y * 30 // h))
    if full:
        for k in range(6):
            d.rounded_rectangle([120 + k * 290, 620, 360 + k * 290, 900], radius=24, fill=(245, 244, 238))
    else:
        d.ellipse([w * .25, h * .2, w * .75, h * .8], fill=(183, 133, 63))
    im.save(path)
    return path


def tb(slide, x, y, w, h, text, size=18, bold=False, color=INK, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    for n, line in enumerate(text.split('\n')):
        p = tf.paragraphs[0] if n == 0 else tf.add_paragraph()
        p.alignment = align
        r = p.add_run()
        r.text = line
        r.font.size, r.font.bold, r.font.color.rgb = Pt(size), bold, color
    return box


def main():
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    L = prs.slide_layouts

    s = prs.slides.add_slide(L[0])
    s.shapes.title.text = '示例合作方材料'
    s.placeholders[1].text = '用于测试 PPTX → HTML 转换 · 虚构内容'

    s = prs.slides.add_slide(L[6])
    tb(s, .9, .6, 11, .9, '一页包含多种元素的版面', 36, True, GREEN)
    tb(s, .9, 1.6, 5.6, 2.2, '第一段正文：文本框里的文字转换后可以直接编辑。\n第二段正文：字号 18pt，行距单倍。\n第三段正文：用于检查换行位置是否一致。', 18)
    tb(s, 7.0, 1.6, 5.4, .6, '右对齐的说明文字', 16, False, GOLD, PP_ALIGN.RIGHT)
    r = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(7.0), Inches(2.4), Inches(2.6), Inches(1.4))
    r.fill.solid(); r.fill.fore_color.rgb = GREEN; r.line.fill.background()
    r.text_frame.text = '圆角矩形'
    p = r.text_frame.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    p.runs[0].font.size, p.runs[0].font.color.rgb, p.runs[0].font.bold = Pt(20), RGBColor(255, 255, 255), True
    r.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    e = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(10.0), Inches(2.4), Inches(1.4), Inches(1.4))
    e.fill.background(); e.line.color.rgb = GOLD; e.line.width = Pt(3)
    c = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(.9), Inches(4.2), Inches(12.4), Inches(4.2))
    c.line.color.rgb = INK; c.line.width = Pt(1.5)
    s.shapes.add_picture(str(png(OUT / 'pic.png', 600, 400)), Inches(.9), Inches(4.6), Inches(3.6), Inches(2.4))
    g = s.shapes.add_group_shape()
    for k in range(3):
        b = g.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(5.0 + k * 2.5), Inches(4.6), Inches(2.2), Inches(2.4))
        b.fill.solid(); b.fill.fore_color.rgb = PAPER if k != 1 else GOLD; b.line.color.rgb = GREEN
        b.text_frame.text = f'组合 {k + 1}'
        b.text_frame.paragraphs[0].runs[0].font.size = Pt(18)
        b.text_frame.paragraphs[0].runs[0].font.color.rgb = INK
    s.notes_slide.notes_text_frame.text = '这是第二页的演讲备注。'

    s = prs.slides.add_slide(L[1])
    s.shapes.title.text = '继承母版样式的要点页'
    body = s.placeholders[1].text_frame
    for n, t in enumerate(['第一条要点：字号和项目符号来自母版', '第二条要点：转换器读取版式与母版的样式链', '第三条要点：二级缩进']):
        p = body.paragraphs[0] if n == 0 else body.add_paragraph()
        p.text = t
        p.level = 1 if n == 2 else 0

    s = prs.slides.add_slide(L[5])
    s.shapes.title.text = '表格页'
    rows, cols = 4, 3
    t = s.shapes.add_table(rows, cols, Inches(.9), Inches(1.8), Inches(11.5), Inches(3.2)).table
    data = [['项目', '2026', '2027'], ['收入（万元）', '620', '1,900'], ['客户数', '46', '200'], ['毛利率', '44%', '48%']]
    for i in range(rows):
        for j in range(cols):
            t.cell(i, j).text = data[i][j]

    s = prs.slides.add_slide(L[6])
    s.shapes.add_picture(str(png(OUT / 'full.png', 1920, 1080, full=True)), 0, 0, prs.slide_width, prs.slide_height)
    tb(s, .9, .6, 11, 1, '整页底图上的文字仍可编辑', 36, True, RGBColor(255, 255, 255))

    s = prs.slides.add_slide(L[6])
    tb(s, .9, .6, 11, 1, '这一页在原稿中被隐藏', 32, True, GREEN)
    s._element.set('show', '0')

    prs.core_properties.title = '示例合作方材料'
    prs.save(OUT / 'sample.pptx')
    print('wrote', OUT / 'sample.pptx')


if __name__ == '__main__':
    main()
