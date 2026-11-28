# 幻灯片 HTML 约定（slide contract）

外壳（`templates/shell.html`）只认下面这个结构，其余写法自由。这是 Agent 产出与外壳之间唯一的接口。

```html
<section class="s"
         data-t="页面标题（缩略图、演讲者视图用）"
         data-g="章节名（缩略图分组）"
         [data-appendix]   第一个附录页加；它和之后所有页都算附录，编号 A1、A2……
         [data-hidden]     隐藏页：演示、PDF 自动跳过；缩略图里可切换
         >
  <div class="stage [dark|tint|alt]">
    <!-- 1920×1080 画布，内容任意 -->
    <aside class="notes">演讲备注（可选，演示时不显示）</aside>
  </div>
</section>
```

## 规则

| 项 | 约定 |
|---|---|
| 画布 | 固定 1920×1080，外壳按窗口等比缩放。只按这个尺寸设计。 |
| 可编辑文字 | 只有 `class="t"` 的元素在编辑模式（E）下可改。所有文字块都要加 `.t`：标题、段落、列表（加在 `ul` 上即可）、表格单元格、指标数字、页脚说明。 |
| 页码 | 由外壳计算：正文 01、02……；附录 A1、A2……；隐藏页不占页码。不要在页面里手写页码。 |
| 版本 / 日期 | 写 `%%VERSION%%`、`%%DATE%%`、`%%TITLE%%`，构建时替换。版本号来源唯一：`deck.json` 的 `version`。 |
| 备注 | `<aside class="notes">` 放在 `.stage` 内，可含 `<p>`。 |
| 逐步出现 | 元素加 `data-step="1"`、`"2"`……；同一数字的一起出现。打印、缩略图、手机、编辑模式下全部显示。 |
| 交互元素 | 可点的卡片、按钮加 `class="noadv"`，否则点击会被当作翻页。`a / button / input` 自动豁免。 |
| 保留前缀 | `dk-` 开头的 id、class、data 属性留给外壳；幻灯片不要使用。 |
| 禁止 | `<script>`、外链资源（`http(s)://` 图片、字体、CSS）、`position:fixed`。 |
| 图片 | 放 `assets/`，相对路径引用；构建时转 base64 嵌入，大 PNG 自动转 WebP。 |
| 样式 | 优先用 `components.css` 的类和 `theme.css` 的变量；个别页可用 `style=""`；整套自定义样式写进 deck 目录的 css 文件，并在 `deck.json` 的 `"css": ["custom.css"]` 里登记。 |

## 两种排版方式

| 方式 | 适合 | 说明 |
|---|---|---|
| 流式布局（推荐） | 新做的 deck | `.frame` + grid / flex 组件；改字后自动重排。 |
| 绝对定位 | PPTX 转换、像素级还原 | 元素加 `class="e"`（文字块 `class="e t"`）+ `left/top/width/height`；改字后不会重排，注意溢出。 |

## 源目录结构

```
my-deck/
├── deck.json        {"title", "name", "version", "date": "auto", "theme", "output": "dist", "css": [], "watermark": "", "readonly": false}
├── slides/          01-cover.html, 02-problem.html … 按文件名顺序拼接；每个文件一或多个 <section>
├── assets/          图片
└── dist/            构建输出：<name>-<version>.html（只读版加 -readonly）
```

## 运行时（外壳）行为，供参考

- 保存（⌘S / Ctrl+S）：克隆 DOM，删除所有 `[data-dk-rt]` 运行时节点、`contenteditable`、`dk-` 类名和缩放变量，另存为 `<标题>-<版本>-编辑于MMDD-HHmm.html`。`data-hidden` 等属性保留。
- 脚本接口：`window.dk`（`go / next / prev / state / labels / preparePrint / cleanupPrint / serialize / openPresenter …`），供 `scripts/` 和测试使用。
