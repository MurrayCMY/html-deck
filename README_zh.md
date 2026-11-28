# html-deck：单文件 HTML 演示稿

[English README](README.md)

**一个离线 `.html` 文件：打开即演示，按 E 直接改字与备注，一键导出带水印 PDF，专为 AI Agent 设计的演示稿工作流。**

![html-deck 演示](docs/demo.gif)

分工清晰：**AI Agent 只负责写干净的 `<section class="s">` 幻灯片内容；`html-deck` 负责“能演、能改、能查、能发”。**

---

## 核心特性

- **单文件离线可用**：双击 `.html` 即可在 Chrome、Safari、Edge 或手机微信打开；自动嵌入图片（大 PNG 自动转 WebP）和思源黑体子集，Mac / Windows 显示一致。
- **开箱即用的演示体验**：键盘/触控板翻页、章节缩略图（`G`，支持 `H` 隐藏备用页与拖拽排序）、双屏演讲者视图（`S`，含备注、下一页预览与计时器）、黑屏（`B`）、手机竖屏自动切换纵向阅读。
- **上台前直接改字与备注**：按 `E` 进入编辑模式，点击虚线框直接改字，或打开底部备注框修改讲稿；`⌘S / Ctrl+S` 另存为干净的新文件（无运行时残留，带未保存离开提醒）。用 `sync_edits.py` 可一键同步回 `slides/*.html` 源码。
- **Agent 自动化质检**：`check_deck.py` 用无头 Chromium 逐页检查文字溢出、裁切、安全边距、字体缺字、外链资源、未标 `.t` 的不可编辑文字和中文排版规范，输出 `report.md` 与 `overview.png`。
- **一键发布**：导出 1920×1080 带水印 PDF、高清 PNG、只读分发版（`--readonly`）、演讲逐字稿（Markdown / Word），以及从已有 PPTX 转换为可编辑 HTML deck。
- **中英文双语**：支持 `--lang zh|en`（自动切换外壳界面语言与文案检查规则）。

---

## 快速开始

### 1. 安装依赖

需要 Python 3.9+，浏览器支持 Playwright 自带 Chromium 或本机已安装的 Chrome / Edge。

```bash
pip install -r requirements.txt
# 如果本机未装 Chrome / Edge，再执行：
python -m playwright install chromium
# 下载思源黑体（SIL OFL 1.1）用于自动子集化：
python scripts/subset_fonts.py --download
```

### 2. 新建 → 构建 → 自检 → 导出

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
```

### 3. 浏览器改字回写源码 & PPTX 转换

```bash
# 把浏览器里 E -> Ctrl/Cmd+S 另存的修改同步回 slides/*.html，再升版本号构建
python scripts/sync_edits.py my-deck/dist/my-deck-v1-编辑于1128-1400.html my-deck
python scripts/build_deck.py my-deck --bump

# 将现有 PPTX 转换为可编辑 HTML deck
python scripts/pptx_to_html.py 原稿.pptx -o output-deck
```

---

## 安装为 Agent Skill

将本仓库放到对应工具的 skills 目录即可：

- **Claude Code**：`~/.claude/skills/html-deck`（或项目内 `.claude/skills/html-deck`）
- **Antigravity**：`~/.gemini/antigravity/skills/html-deck`
- **Cursor / Codex / OpenCode**：在规则或 skills 配置中引入 `SKILL.md`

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
| `S` | 演讲者视图（倒计时节奏条、`A-/A+` 备注字号调节、黑屏开关、下一页预览） |
| `P` | 导出 PDF 对话框（可加水印、选择是否含附录/隐藏页） |
| `F` | 全屏 / 退出全屏 |
| `B` / `.` | 黑屏，任意键恢复 |
| 数字 + `Enter` / `A` + 数字 + `Enter` | 跳到正文第 N 页 / 附录 AN |
| `?` | 查看快捷键 |

URL 参数：`?wm=水印文字`（临时屏幕水印）、`?readonly`（只读隐藏编辑入口）、`?lang=en`（切换英文界面）、`?present`（手机端强制演示模式）。

---

## 开源协议

MIT License，详见 [LICENSE](LICENSE)。思源黑体（Noto Sans SC）遵循 SIL OFL 1.1 协议。
