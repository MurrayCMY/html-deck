# html-deck：单文件 HTML 演示稿

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB.svg)](requirements.txt)
[![CI](https://github.com/MurrayCMY/html-deck/actions/workflows/test.yml/badge.svg)](https://github.com/MurrayCMY/html-deck/actions/workflows/test.yml)

[English README](README.md)

**一个离线 `.html` 文件：打开即演示，按 E 直接改字、加现场提示卡与换图，一键导出带水印 PDF，专为 AI Agent 设计的演示稿 Skill。**

![html-deck 演示](docs/demo.gif)

分工清晰：**AI Agent 只负责写干净的 `<section class="s">` 幻灯片内容；`html-deck` 负责“能演、能改、能查、能发”。**

---

## 核心特性

- **单文件离线可用**：双击 `.html` 即可在 Chrome、Safari、Edge 或手机微信打开；自动嵌入图片（大 PNG 转 WebP）和思源黑体子集，Mac / Windows 显示一致。
- **演讲者控制台（`S`）**：双屏实时同步，含当前页/下一页预览、**底部缩略图条一键跨页跳转**（不打扰观众大屏）、目标倒计时与节奏进度条（`5–30 分钟`）、`A-/A+` 备注字号调节、黑屏开关与一键 `EN / 中文` 语言切换。
- **上台前直接改稿（`E`）**：点击虚线框直接改字；点击 **「+ 提示卡」** 添加可拖拽的现场公告框（如会场 Wi-Fi 密码、Slido 互动码，支持磨砂/白底/主题色 3 种风格）；点击图片直接替换；底部备注框实时改讲稿；`⌘S / Ctrl+S` 另存干净新文件，并用 `sync_edits.py` 回写 `slides/*.html` 源码。
- **现场演示工具**：`/` 或 `⌘K` 快速搜页、`L` 激光笔、`G` 章节缩略图（支持 `H` 隐藏备用页与拖拽排序）、`B` 黑屏、手机竖屏自动切换纵向阅读。
- **Agent 自动化质检**：`check_deck.py` 用无头 Chromium 逐页检查文字溢出、裁切、安全边距、字体缺字、外链资源、未标 `.t` 的不可编辑文字和中文排版规范，输出 `report.md` 与 `overview.png`。
- **一键发布与导入**：导出 1920×1080 带水印 PDF、高清 PNG、只读分发版（`--readonly`）、演讲逐字稿（Markdown / Word），以及从已有 PPTX 转换为可编辑 HTML deck。

---

## 安装为 Agent Skill

```bash
# Claude Code（全局安装）
git clone https://github.com/MurrayCMY/html-deck.git ~/.claude/skills/html-deck

# Antigravity（全局安装）
git clone https://github.com/MurrayCMY/html-deck.git ~/.gemini/antigravity/skills/html-deck

# Cursor / Codex / OpenCode：克隆后在规则或 skills 配置中指向 SKILL.md
git clone https://github.com/MurrayCMY/html-deck.git
```

安装依赖（Python 3.9+）：

```bash
cd html-deck
pip install -r requirements.txt
# 如果本机未装 Chrome / Edge，再执行：
python -m playwright install chromium
# 下载思源黑体（SIL OFL 1.1）用于自动子集化：
python scripts/subset_fonts.py --download
```

---

## 快速开始（CLI）

```bash
# 1) 初始化源目录（主题：forest | navy | mono；语言：zh | en）
python scripts/new_deck.py my-deck --title "样例科技 · 融资路演" --theme forest

# 2) 构建单文件 HTML -> my-deck/dist/my-deck-v1.html
python scripts/build_deck.py my-deck

# 3) 自动化自检 -> my-deck/dist/my-deck-v1-check/report.md 与 overview.png
python scripts/check_deck.py my-deck/dist/my-deck-v1.html

# 4) 导出带水印 PDF / 单页 PNG / 演讲逐字稿
python scripts/export_pdf.py my-deck/dist/my-deck-v1.html --watermark "仅供评估 · 2026-11-28"
python scripts/export_pdf.py my-deck/dist/my-deck-v1.html --png --pages 3,7,A1 --scale 2
python scripts/export_notes.py my-deck/dist/my-deck-v1.html

# 5) 把浏览器里 E -> Ctrl/Cmd+S 另存的修改同步回 slides/*.html，再升版本号构建
python scripts/sync_edits.py my-deck/dist/my-deck-v1-编辑于1128-1400.html my-deck
python scripts/build_deck.py my-deck --bump

# 6) 将现有 PPTX 转换为可编辑 HTML deck
python scripts/pptx_to_html.py 原稿.pptx -o output-deck
```

---

## 在其他 AI 里使用（ChatGPT、Grok、Gemini 网页版等）

如果使用的 AI 工具没有本地 Skill 运行环境：

1. 把 `references/slide-contract.md` 和 `references/authoring-guide.md` 作为附件上传（或直接粘贴进对话）。
2. 让模型**只输出 `<section class="s" data-t="..." data-g="...">` 幻灯片片段**，不要写 `<html>`、`<head>` 或 `<script>`。
3. 把生成的片段保存为 `my-deck/slides/01-slides.html`，在本地运行 `python scripts/build_deck.py my-deck` 即可打包成完整演示稿。

---

## 快捷键一览

| 按键 | 功能 |
|---|---|
| `→` / `空格` / `←` | 下一页 / 上一页（含 `data-step` 时先逐步出现） |
| `/` 或 `⌘K` / `Ctrl+K` | 快速搜索页面（按标题、章节或页码即时跳转） |
| `G` | 缩略图总览（`H` 隐藏/显示，鼠标拖拽调整顺序） |
| `L` | 激光笔开关（按 `L` 或 `Esc` 关闭） |
| `E` | 编辑模式（改字、点「+ 提示卡」加现场 Wi-Fi/公告框、点图片换图、改备注，`⌘S / Ctrl+S` 另存） |
| `S` | 演讲者视图（底部缩略图跨页跳转、倒计时节奏条、`A-/A+` 备注字号、黑屏开关、`EN/中文` 切换） |
| `P` | 导出 PDF 对话框（可加水印、选择是否含附录/隐藏页） |
| `F` | 全屏 / 退出全屏 |
| `B` / `.` | 黑屏，任意键恢复 |
| 数字 + `Enter` / `A` + 数字 + `Enter` | 跳到正文第 N 页 / 附录 AN |
| `?` | 查看快捷键 |

URL 参数：`?wm=水印文字`（临时屏幕水印）、`?readonly`（只读隐藏编辑入口）、`?lang=en` / `?lang=zh`（切换界面语言）、`?present`（手机端强制演示模式）。

---

## 开源协议

MIT License，详见 [LICENSE](LICENSE)。思源黑体（Noto Sans SC）遵循 SIL OFL 1.1 协议。
