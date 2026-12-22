# PDF 导出模板库 (`resources/pdf-templates/`)

`export_book.ps1` 默认导出 `.txt` 格式；当显式指定 `-Format pdf` 时，可通过 `-PdfTemplate <模板名>` 选择以下内置排版模板，或在工作区 `templates/pdf/<模板名>/` 中自定义个人模板。

## 统一版式规范

所有 PDF 模板均遵循以下排版约定：
- **极简封面**：仅展示小说书名与作者名，从工作区本地配置文件 `ink-loom.local.json` 读取（不上传远程）；初次导出 PDF 且配置缺失时询问一次并自动保存，后续不再重复提问。
- **可跳转超链接目录**：点击目录中的卷名或章节名即可直接跳转到对应页。
- **分卷独立成页**：每卷开头自动单开一页居中卷扉页（不带页眉页脚）。
- **正文排版统一**：中文宋体（SimSun / STSong / Noto Serif SC）+ 英文/数字 Times New Roman，段首缩进 2 字符，1.5 倍行距，段前 0，段后 6 磅。

---

## 内置模板一览

| 模板 ID | 名称 | 开本与纸张 | 风格特色 | 适用场景 |
| :--- | :--- | :--- | :--- | :--- |
| `classic-book`（默认） | 经典平装书 | A5 (`148mm × 210mm`) | 上下横线极简封面、页眉书名与横线页码、星芒场景分隔 | 通用长篇小说、实体书质感阅读 |
| `gufeng-scroll` | 古风典籍 | A5 (`148mm × 210mm`) | 宣纸米白底色、楷体标题、朱砂双框封面与卷扉页 | 武侠、仙侠、历史权谋、志怪古风 |
| `modern-clean` | 现代极简 | A4 (`210mm × 297mm`) | 微软雅黑左竖线标题、宽页边距批注留白、清爽横线分隔 | 都市、悬疑、科幻、编辑审稿打印 |
| `mobile-reader` | 便携屏读 | 竖屏 (`108mm × 180mm`) | 窄边距、12.5pt 大字号高对比、无页眉紧凑章首 | 手机、Kindle、墨水屏随身追读 |

---

## 模板视觉样例

### 1. `classic-book`（默认 · 经典平装书）
![classic-book 模板样例](./previews/classic-book.png)

### 2. `gufeng-scroll`（古风典籍 · 宣纸朱砂风）
![gufeng-scroll 模板样例](./previews/gufeng-scroll.png)

### 3. `modern-clean`（现代极简 · A4 审稿版）
![modern-clean 模板样例](./previews/modern-clean.png)

### 4. `mobile-reader`（便携屏读 · 手机 / 墨水屏）
![mobile-reader 模板样例](./previews/mobile-reader.png)

---

## 常用命令与本地作者配置

```powershell
# 查看所有可用模板（含工作区自定义模板）
powershell -NoProfile -ExecutionPolicy Bypass -File "<skill_dir>/scripts/export_book.ps1" -ListTemplates

# 导出为 PDF（默认使用 classic-book；若尚未配置 ink-loom.local.json，首次传入 -Author 会自动保存）
powershell -NoProfile -ExecutionPolicy Bypass -File "<skill_dir>/scripts/export_book.ps1" `
  -BookDir "books/<book-name>" `
  -Format pdf `
  -PdfTemplate gufeng-scroll `
  -Author "你的笔名"
```

- **本地作者配置文件**：默认读写工作区根目录 `ink-loom.local.json`（已加入 `.gitignore`，不会提交到远程仓库）。配置一次后，后续导出 PDF 无需再传 `-Author`。

## 自定义工作区 PDF 模板

在工作区根目录创建 `templates/pdf/<my-template>/`（与 Skill 本体分离，升级 Skill 不会被覆盖），放入两个文件即可自动识别：
1. `style.css`（必需）：支持标准 CSS `@page`（含 `@page cover`、`@page toc`、`@page volume`）及占位符 `{{BOOK_TITLE}}`；正文节点结构为 `.cover-page`、`.toc-page`（内含 `.toc-volume a` 与 `.toc-item a`）、`.volume-page`、`.chapter`（含 `.chapter-title`、`.chapter-body`、`.scene-break`）。
2. `template.json`（可选）：配置 `display_name`、`description`、`page_size`、`toc_title`、`show_cover`、`show_toc`、`show_volume_headers`、`page_break_per_chapter`。

> 也可直接向 `-PdfTemplate` 传入某个 `.css` 文件路径或自定义模板目录路径。
