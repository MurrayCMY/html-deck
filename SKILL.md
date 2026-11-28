---
name: html-deck
description: 生成和修改“单文件 HTML 演示稿”（路演 deck、会议材料、合作方材料）：一个离线 .html，打开即可演示（翻页、缩略图、全屏、演讲者视图），按 E 直接改字另存，一键导出带水印的 PDF。也能把 PPTX 转成可编辑的 HTML deck。用户说“做一份 deck / 路演 PPT / 演示稿”“把这个 PPTX 转成 HTML”“改一下 deck 第 N 页”“导出 PDF 发投资人”“做个只读版加水印”时使用。不做拖拽式编辑器、在线协作和访问统计。
---

# html-deck：单文件 HTML 演示稿

分工：**你（Agent）负责内容和版式；本 Skill 负责“能演、能改、能发”。**
你只写 `<section class="s">` 幻灯片片段，演示外壳、字体、图片嵌入、检查和导出都交给脚本。

脚本都在本 Skill 的 `scripts/` 目录，下文 `$SKILL` 指本 Skill 根目录。依赖：Python 3.9+、`pip install -r $SKILL/requirements.txt`；浏览器用 Playwright 自带 Chromium，或本机 Chrome / Edge。

## 工作流程

### A. 新做一份 deck

1. **先写故事线**：列出每页一句结论（10–20 页），按章节分组，确认后再写页面。信息不足时先问用户：用途、听众、时长、必须出现的数据。
2. **建目录**：`python $SKILL/scripts/new_deck.py <目录> --title "公司 · 用途" [--theme forest|navy|mono] [--lang zh|en]`
3. **写页面**：在 `<目录>/slides/` 下写 `01-xxx.html`、`02-xxx.html`……（按文件名顺序拼接，一个文件可放多页）。严格遵守 `references/slide-contract.md`，版式用 `references/authoring-guide.md` 里的组件类。图片放进 `<目录>/assets/`，用相对路径引用。
4. **构建**：`python $SKILL/scripts/build_deck.py <目录>` → `<目录>/dist/<名称>-<版本>.html`
5. **自检，修到 0 错误**：`python $SKILL/scripts/check_deck.py <dist 文件>`，读 `report.md`，并**查看** `overview.png` 和有问题页面的截图。修改页面 → 重新构建（`--force` 覆盖当前版本）→ 再检查，直到“通过”。警告也尽量修掉。
6. **交付**：告诉用户文件路径和用法（打开即演示，`?` 看快捷键，`/` 或 `⌘K` 搜页，`L` 激光笔，`E` 编辑文字/备注/换图/加现场提示卡，`G` 缩略图隐藏/拖拽排序，`P` 导出 PDF，`S` 演讲者视图含倒计时与备注字号调节）。

### B. 修改已有 deck

- **有源目录**（deck.json + slides/）：改 `slides/*.html`，然后 `build_deck.py <目录> --bump`（版本号 +1，生成新文件，从不覆盖旧版本），再跑 `check_deck.py`。
- **用户自己在浏览器里改过并另存了**：先用 `python $SKILL/scripts/sync_edits.py <另存文件.html> <源目录>` 把改动同步回 `slides/*.html`，再 `build_deck.py <源目录> --bump` 重新构建（更新字体子集和版本号）。
- **只有一个 .html**（无源目录）：直接改这个文件里的 `<section>`，再 `build_deck.py <文件> --bump` 重新构建。
- 改单页时只动那一页，保留 `data-t / data-g / data-hidden / data-appendix` 等属性和 `.notes` 备注。

### C. PPTX → HTML

`python $SKILL/scripts/pptx_to_html.py 原稿.pptx [-o 目录] [--title 标题]`
生成源目录 + `dist/*.html` + `convert-report.md`。读报告，把“整页位图”“图表未转换”“SmartArt”等列给用户。转换结果是绝对定位版式，改字不会自动重排；要大改版面，建议按 A 流程用流式布局重做那几页。

### D. 发布

- PDF：`python $SKILL/scripts/export_pdf.py <deck.html> [--watermark "机构名 · 仅供评估 · 日期"] [--no-appendix] [--hidden]`（与浏览器里按 P 导出一致）
- 只读分发版：`build_deck.py <目录或文件> --readonly --watermark "仅供 XX 评估"`（无编辑入口，屏幕和 PDF 都带水印）
- 单页图片：`export_pdf.py <deck.html> --png --pages 3,7,A1 --scale 2`
- 演讲逐字稿：`python $SKILL/scripts/export_notes.py <deck.html 或 目录> [-o script.md | --docx]`
- 临时屏幕水印：发链接时在文件名后加 `?wm=水印文字`（`?lang=en` 可临时切换英文界面）

## 写页面的硬规则（详见 references/）

1. 每页结构：`<section class="s" data-t="页标题" data-g="章节"><div class="stage">…</div></section>`；画布固定 1920×1080，只按这个尺寸设计。
2. **所有可编辑文字块加 `class="t"`**（标题、段落、列表 ul、表格单元格、数字）。外壳只让 `.t` 可编辑。
3. 内容放在 `<div class="frame">` 里（四周 120px 留白）；页脚来源、版本放 `<div class="foot">`。
4. 每页标题写成一句结论；正文字号 ≥ 15px（组件默认 22–28px）。
5. **视觉优先**：至少 40–50% 的页面配有真实视觉元素（`assets/` 图片、SVG 数据曲线图、产品界面 Mockup、线性图标或架构图），避免连续 3 页纯文字。有图像生成能力时为封面/关键页生成克制配图，不要留 `.ph` 占位框给用户。
6. 版本号和日期用 `%%VERSION%%`、`%%DATE%%`，构建时统一填入。
6. 演讲备注写在 `.stage` 里的 `<aside class="notes">`，每页 2–3 句讲稿。
7. 可点的交互元素加 `class="noadv"`，否则点击会翻页。
8. 类名不要以 `dk-` 开头（留给外壳）；不要写 `<script>`；不要用外链图片 / 字体 / CSS。
9. 附录：第一个附录页加 `data-appendix`，之后全部算附录（A1、A2…）。备用页加 `data-hidden`。
10. 逐步出现：给元素加 `data-step="1"`、`data-step="2"`……，克制使用。

## 不要做

- 不要手写或修改外壳（翻页、缩略图、编辑等逻辑）；只写 section。
- 不要在 slides 里用 `position:absolute` 堆满整页（PPTX 转换除外）——流式布局改字后能自动重排。
- 不要跳过 check_deck；交付前必须 0 错误。
- 不要编造数据；示例数字要标“示例”。

## 参考文件

- `references/slide-contract.md`：幻灯片 HTML 约定（接口，必须遵守）
- `references/authoring-guide.md`：写作规范 + 组件类目录 + 版式示例
- `references/pitfalls.md`：踩过的坑
- `references/check-rules.example.json`：文案检查规则（禁用词、全半角、数字单位空格）
- `examples/demo-deck/`：完整示例源目录（虚构公司），可直接照抄版式
- 无 Skill 机制的模型（ChatGPT、Grok 等）：见 README “在其他 AI 里使用”
