<p align="center">
  <img src="docs/images/banner.svg" alt="html-deck：专为 AI Agent 设计的单文件离线 HTML 演示稿" width="100%">
</p>

<p align="center">
  <b>专为 AI Agent 设计的单文件离线 HTML 演示稿 Skill。</b><br>
  一个可随身携带的 <code>.html</code> 文件：打开即演示，上台前直接改字加提示卡，一键导出带水印 PDF。
</p>

<p align="center">
  <a href="https://github.com/MurrayCMY/html-deck/actions/workflows/test.yml"><img alt="CI" src="https://img.shields.io/github/actions/workflow/status/MurrayCMY/html-deck/test.yml?branch=main&style=flat-square&label=CI&labelColor=141413"></a>
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-2f2e2b?style=flat-square&labelColor=141413"></a>
  <img alt="Python 3.9+" src="https://img.shields.io/badge/python-3.9%2B-2f2e2b?style=flat-square&labelColor=141413">
  <img alt="中英双语" src="https://img.shields.io/badge/lang-EN%20%7C%20%E7%AE%80%E4%BD%93%E4%B8%AD%E6%96%87-2f2e2b?style=flat-square&labelColor=141413">
  <img alt="单文件离线" src="https://img.shields.io/badge/format-single--file%20HTML-2f2e2b?style=flat-square&labelColor=141413">
</p>

<p align="center">
  <a href="#界面一览">界面一览</a> &nbsp;·&nbsp;
  <a href="#核心能力">核心能力</a> &nbsp;·&nbsp;
  <a href="#快速开始">快速开始</a> &nbsp;·&nbsp;
  <a href="#交给-ai-agent-使用">AI Agent</a> &nbsp;·&nbsp;
  <a href="#快捷键">快捷键</a> &nbsp;·&nbsp;
  <a href="README.md">English</a>
</p>

<br>

<p align="center">
  <img src="docs/images/zh/hero.png" alt="html-deck 演示效果" width="100%">
  <br>
  <sub><b>单文件离线演示稿</b> — 内嵌字体子集与 WebP 图片，在 macOS、Windows 与手机微信中保持一致排版。</sub>
</p>

---

## 为什么做 html-deck

AI Agent 非常擅长梳理故事线、写干净的 HTML/CSS，却很难把 PowerPoint XML 调得精致；而创始人上台前依然需要一份离线可靠、随时能改字/贴会场 Wi-Fi 密码、并且能一键导出带水印 PDF 的正式演示稿。

`html-deck` 的分工很克制：**AI Agent 只负责写干净的 `<section class="s">` 幻灯片内容；本 Skill 负责“能演、能改、能查、能发”。**

| | PowerPoint / 在线幻灯片 | **html-deck** |
|---|---|---|
| **AI 编写体验** | 容易错位、套模板感重 | **语义化 HTML + 克制的 CSS 设计系统** |
| **交付前质检** | 肉眼逐页排查 | **无头 Chromium 自动化自检**（溢出、缺字、文案、总览图） |
| **离线播放** | 依赖软件、跨系统丢字体 | **单个 `.html` 文件**，自动嵌入 WebP 图片与思源黑体子集 |
| **临场改稿** | 改源文件 → 重新导出发送 | **浏览器按 `E` 直接改字、换图、加现场提示卡**，一键另存 |

---

## 界面一览

<table>
  <tr>
    <td width="50%" valign="top">
      <img src="docs/images/zh/presenter.png" alt="演讲者控制台" width="100%">
      <br>
      <sub><b>演讲者控制台（<code>S</code>）</b> — 当前页/下一页预览、目标倒计时节奏条、<code>A-/A+</code> 备注字号、黑屏开关、一键 <code>EN / 中文</code> 切换，以及<b>底部缩略图条随时跨页跳转</b>。</sub>
    </td>
    <td width="50%" valign="top">
      <img src="docs/images/zh/edit-callout.png" alt="浏览器编辑模式与现场提示卡" width="100%">
      <br>
      <sub><b>临场编辑与现场提示卡（<code>E</code>）</b> — 磨砂顶部编辑栏、点击改字、点击图片直接替换、底部改备注，以及可拖拽的 <code>+ 提示卡</code>（如会场 Wi-Fi 密码，支持磨砂/白底/主题色）。</sub>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <img src="docs/images/zh/overview.png" alt="章节缩略图总览" width="100%">
      <br>
      <sub><b>章节缩略图总览（<code>G</code>）</b> — 按章节分组展示；按 <code>H</code> 隐藏/显示备用页，支持鼠标拖拽直接调整页面顺序。</sub>
    </td>
    <td width="50%" valign="top">
      <img src="docs/images/zh/search.png" alt="快速搜页弹窗" width="100%">
      <br>
      <sub><b>快速搜页（<code>/</code> 或 <code>⌘K</code>）</b> — 答疑环节输入标题、章节或页码，回车直达对应正页或附录。</sub>
    </td>
  </tr>
</table>

---

## 核心能力

<table>
  <tr>
    <td width="33%" valign="top">
      <h4>演讲者控制台</h4>
      双屏实时同步，含目标倒计时与节奏条（<code>5–30 分钟</code>）、步骤进度点、<code>A-/A+</code> 备注缩放、黑屏开关与底部缩略图跨页跳转条。
    </td>
    <td width="33%" valign="top">
      <h4>浏览器临场编辑 &amp; 提示卡</h4>
      按 <code>E</code> 改字、换图、改讲稿，或点 <code>+ 提示卡</code> 贴出会场 Wi-Fi / 互动码，<code>⌘S</code> 另存干净新文件（无任何运行时残留）。
    </td>
    <td width="33%" valign="top">
      <h4>改稿回写源码</h4>
      <code>sync_edits.py</code> 可把浏览器里另存的修改精准同步回 <code>slides/*.html</code>，并自动保留页脚的 <code>%%VERSION%%</code> 占位符。
    </td>
  </tr>
  <tr>
    <td valign="top">
      <h4>Chromium 自动化自检</h4>
      <code>check_deck.py</code> 逐页检查文字溢出、裁切、安全边距、字体缺字、外链、未标 <code>.t</code> 的不可编辑文字及中文排版规范，输出 <code>report.md</code> 与总览图。
    </td>
    <td valign="top">
      <h4>带水印 PDF &amp; 高清 PNG</h4>
      浏览器按 <code>P</code> 或命令行导出 <code>1920×1080</code> PDF 与 2× PNG，支持自定义水印、附录/隐藏页开关、只读分发版与 <code>?wm=</code> 链接水印。
    </td>
    <td valign="top">
      <h4>PPTX 导入 &amp; 逐字稿导出</h4>
      <code>pptx_to_html.py</code> 将现有 PPTX 转为可编辑 HTML 并输出转换报告；<code>export_notes.py</code> 一键导出演讲备注为 Markdown 或 Word（<code>.docx</code>）。
    </td>
  </tr>
  <tr>
    <td valign="top">
      <h4>单文件离线打包</h4>
      大图自动转 WebP 嵌入，思源黑体自动按实际用字子集化为 WOFF2；内置 <code>--bump</code> 版本递增，永不覆盖旧版本。
    </td>
    <td valign="top">
      <h4>现场演示工具</h4>
      快速搜页（<code>/</code> / <code>⌘K</code>）、激光笔（<code>L</code>）、逐步出现（<code>data-step</code>）、黑屏（<code>B</code>），手机竖屏自动切换纵向阅读。
    </td>
    <td valign="top">
      <h4>中英双语 &amp; 多主题</h4>
      完整支持 <code>zh / en</code> 双语界面与文案规则，内置 <code>forest</code>、<code>navy</code>、<code>mono</code> 三套克制主题，换品牌色只改一个 CSS 文件。
    </td>
  </tr>
</table>

---

## 交给 AI Agent 使用

支持 **Claude Code、Antigravity、Cursor、Codex、OpenCode** 等支持 Skill / 规则文件的 Agent：

```bash
# Claude Code（全局安装）
git clone https://github.com/MurrayCMY/html-deck.git ~/.claude/skills/html-deck

# Antigravity（全局安装）
git clone https://github.com/MurrayCMY/html-deck.git ~/.gemini/antigravity/skills/html-deck
```

安装依赖（Python 3.9+）：

```bash
pip install -r requirements.txt
python -m playwright install chromium          # 若本机未装 Chrome / Edge
python scripts/subset_fonts.py --download      # 下载思源黑体（SIL OFL 1.1）
```

<details>
<summary><b>在其他 AI 里使用（ChatGPT、Grok、Gemini 网页版等）</b></summary>

1. 上传或粘贴 `references/slide-contract.md` 和 `references/authoring-guide.md`。
2. 让模型**只输出 `<section class="s" data-t="..." data-g="...">` 幻灯片片段**，不要写 `<html>`、`<head>` 或 `<script>`。
3. 保存到 `my-deck/slides/01-slides.html`，本地运行 `python scripts/build_deck.py my-deck` 即可打包。
</details>

---

## 快速开始

```bash
# 1) 初始化源目录（主题：forest | navy | mono；语言：zh | en）
python scripts/new_deck.py my-deck --title "样例科技 · 融资路演" --theme forest

# 2) 构建单文件 HTML -> my-deck/dist/my-deck-v1.html
python scripts/build_deck.py my-deck

# 3) 自动化自检 -> my-deck/dist/my-deck-v1-check/report.md 与 overview.png
python scripts/check_deck.py my-deck/dist/my-deck-v1.html

# 4) 导出带水印 PDF 或演讲逐字稿
python scripts/export_pdf.py my-deck/dist/my-deck-v1.html --watermark "仅供评估 · 2026-11-28"
python scripts/export_notes.py my-deck/dist/my-deck-v1.html

# 5) 浏览器改字后同步回 slides/*.html 并升版本重新构建
python scripts/sync_edits.py my-deck/dist/my-deck-v1-编辑于1128-1400.html my-deck
python scripts/build_deck.py my-deck --bump
```

---

## 工作流

```mermaid
%%{init: {'theme': 'base', 'themeVariables': { 'primaryColor': '#F6F5F1', 'primaryTextColor': '#141413', 'primaryBorderColor': '#D8D6CE', 'lineColor': '#6E6B63', 'secondaryColor': '#EFEEE8', 'tertiaryColor': '#FFFFFF' }}}%%
flowchart LR
    A["AI Agent 编写<br/>slides/*.html + assets/"] --> B["build_deck.py<br/>套外壳 + WebP + 字体子集"]
    B --> C["check_deck.py<br/>Chromium 溢出/缺字/文案自检"]
    C --> D["单文件离线 .html<br/>演示、搜页、激光笔、演讲者视图"]
    D --> E["浏览器按 E 改字/加提示卡<br/>Ctrl/Cmd+S 另存干净副本"]
    E --> F["sync_edits.py<br/>回写 slides/*.html 源码"]
    D --> G["export_pdf.py / export_notes.py<br/>带水印 PDF、PNG 与逐字稿"]
```

---

## 快捷键

| 按键 | 功能 |
|---|---|
| `→` / `空格` / `←` | 下一页 / 上一页（含 `data-step` 时先逐步出现） |
| `/` 或 `⌘K` / `Ctrl+K` | 快速搜索页面（标题、章节或页码） |
| `G` | 缩略图总览（`H` 隐藏/显示，拖拽调整顺序） |
| `L` | 激光笔开关（`L` 或 `Esc` 关闭） |
| `E` | 编辑模式（改字、`+ 提示卡`、点击换图、改备注、`⌘S / Ctrl+S` 另存） |
| `S` | 演讲者控制台（底部缩略图跨页跳页、倒计时、`A-/A+` 备注、黑屏、`EN/中文`） |
| `P` | 导出 PDF 对话框（水印、附录与隐藏页开关） |
| `F` / `B` / `?` | 全屏 / 黑屏 / 快捷键说明 |
| 数字 + `Enter` / `A` + 数字 + `Enter` | 跳到正文第 N 页 / 附录 AN |

URL 参数：`?wm=水印文字` · `?readonly` · `?lang=zh|en` · `?present`（手机端强制演示模式）。

---

## 开源协议

[MIT License](LICENSE)。思源黑体（Noto Sans SC，由 `subset_fonts.py` 按需下载）遵循 SIL OFL 1.1 协议。

<br>

<p align="center"><sub>把时间留给观点和表达，而不是反复对齐文本框。</sub></p>
