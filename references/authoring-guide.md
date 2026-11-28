# 写作与版式规范（给 Agent）

## 1. 内容

- **先写故事线，再写页面。** 先列出每页一句结论，用户确认后再展开。
- **每页一个结论句做标题**（`.title`）：“上线14个月，46家付费工厂，续约率93%”，而不是“牵引力”。名词放在 `.kicker` 小标题里。
- 一页只讲一件事；超过 5 条要点就拆页。
- 数字、引用、来源写在页脚 `.foot` 的小字里。没有出处的示例数据标“示例”。
- 每页写 2–3 句演讲备注（`<aside class="notes">`）。
- 中文用全角标点；数字与中文单位之间不加空格（`30%`、`120亿元`、`46家`）；中英文之间可以留一个空格。
- 每次修改升版本号（`build_deck.py --bump`），另存新文件。

## 2. 版面

- 画布 1920×1080，四周留白 ≥ 120px（`.frame` 已经做好）。页脚 `.foot` 例外，位于下边距内。
- 正文字号 ≥ 15px（投屏可读）。默认：正文 28px、小字 22px、页脚 16px、标题 60px。
- 一页最多两种强调色：`--accent`（品牌色）和 `--accent-2`（高亮）。
- 深色页（`.stage.dark`）用于封面、章节页、结束页；正文页用浅色。
- 留白比塞满好；内容少时用 `.body.center` 垂直居中。
- **视觉优先（不要做成纯文字文档）**：整份 deck 至少 40–50% 的页面应包含真正的视觉元素（高清配图/产品截图、SVG 曲线/面积/柱状图、产品界面 Mockup、带图标的流程或架构图），避免连续 3 页纯文字卡片。有图像生成工具时优先生成克制的编辑级配图放进 `assets/`，不要把 `.ph` 占位框留到终稿。

## 3. 标准骨架

```html
<section class="s" data-t="牵引力" data-g="市场">
  <div class="stage">
    <div class="frame">
      <div class="head">
        <p class="kicker t">牵引力</p>
        <h2 class="title t">上线14个月，46家付费工厂，续约率93%</h2>
      </div>
      <div class="body center">
        <!-- 组件放这里 -->
      </div>
    </div>
    <div class="foot"><span class="t">来源：……</span><span>公司名 · %%VERSION%%</span></div>
    <aside class="notes"><p>讲稿……</p></aside>
  </div>
</section>
```

## 4. 组件目录（templates/components.css）

| 类 | 用途 | 写法 |
|---|---|---|
| `.stage.dark / .tint / .alt` | 深色、品牌浅色、浅灰底 | 加在 `.stage` 上 |
| `.frame` (`.center` / `.bottom`) | 内容区，四周 120px | 每页一个 |
| `.head` `.kicker` `.title` `.lead` | 标题区：小标题、结论标题、导语 | |
| `.hero` | 封面 / 章节页超大标题（104px） | |
| `.h2` `.h3` | 二级、三级标题 | |
| `.body` (`.center`) | 标题下方的主体区，自动占满剩余高度 | |
| `.cols-2/3/4` `.split` `.split-r` | 等分栏；5:7、7:5 两栏 | 子元素即各栏 |
| `.rows` `.fill` `.middle` | 纵向排列；占满；垂直居中 | |
| `.card` (`.soft` / `.solid` / `.line`) | 卡片：白底 / 浅色 / 品牌实色 / 线框 | |
| `.badge` `.pill` | 圆形序号；胶囊标签 | |
| `.metric > .num + .label` | 大数字指标；单位用 `<small>` | `<div class="num t">93<small>%</small></div>` |
| `.bullets` `.numbered` | 方块要点；01/02 编号列表（`.big` 放大） | `<ul class="bullets t"><li>…</li></ul>` |
| `table.tbl` | 表格；`.num` 右对齐数字；`tr.hl` 高亮行 | |
| `.bars > .bar` | 水平条形图：标签 / 轨道 / 数值 | `<div class="track"><i style="--v:42%"></i></div>`，`.bar.hl` 高亮 |
| `.vbars > .vbar` | 垂直柱状图（增长曲线 / 财务预测） | `<div class="vbar hl"><div class="col"><span class="val t">3.2亿</span><i style="--v:85%"></i></div><span class="lbl t">2028</span></div>` |
| `.compare > .before + .after` | 对比页（现状 vs 我们） | `.before` 浅灰底，`.after` 品牌色边框，内放 `.tag` + `.bullets` |
| `.flow > .step(.hl)` | 水平流程 / 架构图（自动带箭头） | 子元素 `.step` 间自动渲染 `→`，最后一步可加 `.hl` 高亮 |
| `.timeline > div(.done/.now)` | 时间线 | `<span class="when t">2026 Q2</span>` |
| `.quad > .dot(.us)` | 象限图（竞争格局） | `style="--x:70%;--y:30%"`，加 `.ax-x` `.ax-y` 轴标签 |
| `.quote` `.cite` | 引言 | |
| `.chapter-no` | 章节页大编号 | |
| `.ph` | 图片占位框（仅草稿用，终稿替换为真实图） | |
| `.cover-img` | 图片铺满容器 | `<img class="cover-img" src="assets/x.jpg">` |
| `.bg-img` + `.scrim` / `.scrim-b` | 全屏背景图 + 深色渐变蒙层（封面/结束页） | 放在 `.stage.dark` 内、`.frame` 之前 |
| `.icon` | 48×48 单色线性图标块 | 内嵌 `<svg viewBox="0 0 24 24">…</svg>` |
| `.mockup` | 深色产品界面展示框 | `.mockup-bar` + `.mockup-body`（内可放 SVG 曲线或实时状态） |
| `.chart-svg` | 自适应 SVG 数据图表（折线/面积/曲线图） | 配合 `viewBox` 使用主题 CSS 变量 |
| `.foot` `.brand` | 页脚 | |
| 工具类 | `.muted .ink2 .accent .hl2 .small .big .bold .numf .rule .right .centered .gap-s .gap-l` | |

主题变量（`templates/theme.css`）：`--paper --card --ink --ink-2 --muted --line --accent --accent-2 --accent-soft --dark --on-dark --on-dark-2 --fs-* --pad --gap --radius`。品牌换色只改主题文件；可选主题 `forest`（深绿，默认）、`navy`（深蓝）、`mono`（黑白），或在 `deck.json` 里写 `"theme": "my-theme.css"`。

## 5. 常用页型

| 页型 | 组合 |
|---|---|
| 封面 | `.stage.dark` + `.frame.bottom` + `.kicker` `.hero` `.lead` |
| 三个数字 | `.body.center` + `.cols-3` + `.metric` |
| 要点 + 图 | `.split` + `.bullets.big` + `img.cover-img` 或 `.ph` |
| 三步流程 | `.cols-3` + `.card`（第三张 `.solid`），可加 `data-step` |
| 章节页 | `.stage.dark` + `.frame.center` + `.chapter-no` + `.hero` |
| 市场规模 | `.bars`（TAM / SAM / SOM，`.bar.hl` 高亮目标） |
| 商业模式 / 财务 | `table.tbl` + `tr.hl` 合计行 |
| 竞争格局 | `.quad` |
| 团队 | `.cols-4` + `.card` |
| 路线图 | `.timeline` |
| 融资计划 | `.split` + `.card.solid .metric` + `.bars` |
| 结束页 | `.stage.dark` + `.quote` + `.cite` |

完整示例见 `examples/demo-deck/slides/`。

## 6. 交付前

```
python scripts/build_deck.py <目录> [--bump]
python scripts/check_deck.py <dist/xxx.html>
```

修到 **0 溢出、0 缺字、0 外链、0 JS 错误** 再交付。看 `overview.png`，确认没有空页、错位、文字压图。
