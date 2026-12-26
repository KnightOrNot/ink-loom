---
name: ink-loom
description: >-
  Use this skill to extract writing-style profiles from reference .txt novels in
  corpus/, initialize long-form serialized novel projects under books/, draft
  and revise chapters in a target style while suppressing AI writing tics, run
  quantitative style linting, maintain cross-chapter continuity/foreshadowing
  logs, and export finished books to .txt (default) or styled .pdf with templates.
---

# Ink Loom — 长篇小说风格提炼与连载创作指南

本 Skill 采用**通用创作引擎与个人风格档案解耦**、**核心文风层与可选题材模块解耦**的双重架构，覆盖「语料分析 → 开书立项 → 分章连载写作 → 量化体检与定性润色 → 记忆同步 → 整本多格式导出」全流程。

> **运行时说明**：所有辅助脚本均为零外部依赖的纯 Windows PowerShell 5.1+ 脚本，统一通过以下命令调用：
> `powershell -NoProfile -ExecutionPolicy Bypass -File "<script_path>" ...`

---

## 路径约定与风格档案动态发现

- **`<skill_dir>`**：指代本 `SKILL.md` 所在的安装目录（无论本 Skill 安装在工作区 `.agents/skills/ink-loom/`、全局 `~/.gemini/config/skills/ink-loom/`，还是作为插件内置技能存在于 `plugins/<plugin>/skills/ink-loom/`，所有内部脚本与文档均相对于 `<skill_dir>` 解析）。
- **风格档案发现优先级**（避免把个人偏好写死在 Skill 内部）：
  1. **优先读取当前工作区 `profiles/<profile-name>/`**：扫描其中自包含的风格目录（含 `style-guide.md`、`metrics.json`、可选 `genre-module.md` 与 `examples/`）。
  2. **若工作区尚无 `profiles/`**：回退使用内置通用示例预设 [balanced-literary](./references/presets/balanced-literary/style-guide.md)（完全去作者化，可直接开书），或引导用户将参考 `.txt` 放入 `corpus/` 后执行模式 A 生成专属风格档案。
- **个人实战经验库与本地词典（本地私有，恒定低 Token）**：工作区根目录采用三层分离且全部 `.gitignore`（**严禁写入 `<skill_dir>` 或上传远程**）：
  - **热文件 `ink-loom.lessons.local.md`**（模板：[lessons-template.md](./resources/lessons-template.md)）：仅存 ≤ 15 条带题材标签的单行红线，写前与常规审校**只读本文件**；
  - **冷档案 `ink-loom.lessons-cases.local.md`**（模板：[lessons-cases-template.md](./resources/lessons-cases-template.md)）：存完整 `[L-NNN]` 正反例与归档，常规写章严禁通读；
  - **0 Token 词典 `ink-loom.cliches.local.json`**（模板：[local-cliches-template.json](./resources/local-cliches-template.json)）：个人禁用词/机械口癖正则，`style_lint.ps1` 自动合并扫描。
- **传统文化与典故知识库（本地私有，低 Token 按需检索）**：工作区 `knowledge/` 目录（轻量索引 `INDEX.md` + 主题分档，已 `.gitignore`，**严禁写入 `<skill_dir>` 或上传远程**）；常规写章严禁全量读取，仅在世界观搭建或特定典故考据时先查 `INDEX.md` 再精准读取 1–3 个词条。

---

## 不可妥协的铁律

1. **原创性红线**：从参考文本只学习叙事技法、句段节奏、对话张力与描写颗粒度；**严禁**复刻参考作品的剧情桥段、专有名词、角色姓名或原句复读。
2. **默认逐章确认，按需批量连写**：默认每写完并体检润色好 1 章即停下交付用户审阅；仅当用户明确要求「连写 N 章」时启用批量推进（批量推进时仍须逐章完成写前读档、体检润色与写后记忆同步，绝不跳步）。
3. **写后闭环强制执行**：任何一章正文写完后，必须依次完成：`style_lint.ps1` 量化体检 → 执行 [独立审校门禁](./references/editorial-audit.md) 并逐项对照 [去AI味、时空逻辑与顺口度清单](./references/anti-ai-checklist.md) 全部 10 项（显式输出时空核对与朗读顺口度挑刺改写记录；批量连写与关键高潮章优先派发独立只读审校子代理）→ 同步更新 `04-chapter-log.md` / `01-characters.md` / `03-foreshadowing.md` / `05-timeline-state.md`（并将可复用的语言/语法/时空教训沉淀至工作区 `ink-loom.lessons.local.md`）。
4. **章末钩子轮换防腻**：每章结尾须从 `longform-workflow.md` 定义的 5 类招式（`[余韵留白]`/`[信息悖论]`/`[表里变脸]`/`[轻话藏雷]`/`[异象起势]`）中明确选用并记入 `04-chapter-log.md`，连续 2 章不得重复同一招式。
5. **顺口度优先于机械凑指标 & 阶段性回扫**：严禁为迎合 `style_lint.ps1` 段长/句长数字硬切碎句或硬换生僻怪词；每写满 3–5 章执行一次跨章时空回扫，每卷完结后须完成分卷总复核再开新卷。

---

## 五大工作模式（按需加载对应文档）

### 模式 A：语料分析与风格提炼（Extract / Update Style）
当用户提供参考 `.txt` 小说或要求更新风格档案时执行：
- 阅读流程手册：[风格提炼SOP](./references/style-extraction.md)
- 运行统计与分层抽样脚本：[analyze_corpus.ps1](./scripts/analyze_corpus.ps1)
- 参考空模板目录：[风格档案模板](./references/styles/_template/style-guide.md) 与 [场景范例规范](./examples/README.md)
- 产出落盘至**工作区 `profiles/<profile-name>/`**（含 `style-guide.md`、可选 `genre-module.md`、`metrics.json` 及 `examples/*.md`），**不要**把个人提炼数据写入 `<skill_dir>` 内部。

### 模式 B：开新书 / 初始化长篇工程（Initialize Book）
当用户要开一部新小说时执行：
- 阅读全流程手册的 Phase 1–2：[长篇创作SOP](./references/longform-workflow.md)
- 复制并填充工程模板到 `books/<book-name>/`：
  - [00-bible.md](./resources/book-templates/00-bible.md)
  - [01-characters.md](./resources/book-templates/01-characters.md)
  - [02-outline.md](./resources/book-templates/02-outline.md)
  - [03-foreshadowing.md](./resources/book-templates/03-foreshadowing.md)
  - [04-chapter-log.md](./resources/book-templates/04-chapter-log.md)
  - [05-timeline-state.md](./resources/book-templates/05-timeline-state.md)
- 优先从工作区 `profiles/` 中列出可选风格档案（若无则提供内置 `balanced-literary`），明确绑定 `style-guide.md` 与是否启用 `genre-module.md`，初始化首卷目录 `chapters/vol01/` 与 `export/`，经用户确认设定与开篇细纲后再动笔。

### 模式 C：连载写作与风格闭环（Draft, Lint & Sync）
日常推进章节（单章或「连写 N 章」）时执行：
1. 严格按照 [长篇创作SOP](./references/longform-workflow.md) 的 **Phase 3（写前上下文加载协议）** 读取设定、角色、伏笔、**时空与状态硬账本（`05-timeline-state.md`）**、近 2–3 章摘要、上一章正文尾部、目标风格 `style-guide.md`、1–2 个对应场景范例（优先取 `profiles/<profile>/examples/`，若使用内置预设则取 `<skill_dir>/references/presets/balanced-literary/examples/`）以及**工作区 `ink-loom.lessons.local.md`（若存在）**。
2. 按章细纲撰写正文至 `books/<book-name>/chapters/volNN/chNNN.md`（按全书顺延编号 `ch001.md`、`ch022.md`…，frontmatter 记录 `volume`；旧工程扁平 `chapters/chNNN.md` 仍向后兼容）。
3. 运行量化体检脚本：[style_lint.ps1](./scripts/style_lint.ps1)（传入 `-ProfileDir "<resolved_profile_dir>"` 或 `-MetricsPath`，配合默认词典 [ai_cliches.json](./resources/ai_cliches.json)；若工作区存在 `ink-loom.cliches.local.json` 会自动合并扫描，亦可用 `-LocalClichesPath` 指定）。
4. 对照 [去AI味、时空逻辑与顺口度清单](./references/anti-ai-checklist.md)（全 10 项）及 `ink-loom.lessons.local.md` 历史红线，按 [独立审校门禁](./references/editorial-audit.md) 完成定性润色与《审校核对简报》（批量连写与关键高潮章优先启用独立只读审校子代理）并复检，直至体检过关且无时空/顺口度硬伤。
5. 执行 **Phase 5（写后记忆同步）**，更新摘要、角色状态、伏笔账本、`05-timeline-state.md`，并按需将新教训沉淀至冷档案 `ink-loom.lessons-cases.local.md`、晋升/淘汰热文件 `ink-loom.lessons.local.md` 或下沉至 `ink-loom.cliches.local.json`。
6. **Phase 6（阶段性回扫）**：每写满 3–5 章跑一轮跨章时空与状态一致性回扫；每卷完结后完成分卷总复核并执行热/冷经验库合并、淘汰与归档（[editorial-audit.md](./references/editorial-audit.md)），再开启下一卷。

### 模式 D：导出整本（Export Book：默认 `.txt`，可选模板 `.pdf`）
当用户需要将已写章节合并导出供阅读或审稿时执行（[export_book.ps1](./scripts/export_book.ps1)，自动递归扫描 `chapters/volNN/chNNN.md` 并按卷与章自然序排列，同时向后兼容扁平 `chapters/chNNN.md`）：
- **默认导出 `.txt`**（用户未限定格式时一律走此默认分支）：
  ```powershell
  powershell -NoProfile -ExecutionPolicy Bypass -File "<skill_dir>/scripts/export_book.ps1" `
    -BookDir "books/<book-name>"
  ```
  - 默认输出到 `books/<book-name>/export/<book-name>.txt`（支持 `-OutputPath` 自定义路径，以及 `-Encoding utf8 | utf8bom | gb18030`）。
- **限定导出 `.pdf`（交互确认与版式铁律）**：
  1. **询问模板时必须附带样例图**：当用户要求导出 `.pdf` 但尚未明确指定模板时，先用文字简要说明内置模板特点，并**同时展示各模板的样例图片**（Markdown 图片链接，指向 `<skill_dir>/resources/pdf-templates/previews/<template>.png`）供用户参考选择（详见 [PDF 模板库与样例](./resources/pdf-templates/README.md)）：
     - `classic-book`（默认，A5 经典平装书）：`previews/classic-book.png`
     - `gufeng-scroll`（A5 古风宣纸朱砂风）：`previews/gufeng-scroll.png`
     - `modern-clean`（A4 现代极简审稿版）：`previews/modern-clean.png`
     - `mobile-reader`（手机/墨水屏便携版）：`previews/mobile-reader.png`
     - 若工作区存在 `templates/pdf/<name>/`，一并列出供选（可通过 `-ListTemplates` 查询）。
  2. **本地作者名一次性配置（不上传远程）**：先检查工作区根目录 `ink-loom.local.json` 中的 `author` 字段。若已有值则直接沿用、**不再提问**；若缺失或为空（脚本也会以退出码 `2` 和 `AUTHOR_REQUIRED` 拦截），在询问模板时**一并向用户询问作者署名**，并在执行 `export_book.ps1` 时传入 `-Author "<作者名>"`，脚本会自动写入 `ink-loom.local.json`（已 `.gitignore`），之后不再重复询问。
  3. **统一 PDF 版式标准**：所有模板均保持「极简封面（仅书名+作者名）、可跳转超链接目录、分卷独立成页、正文中文宋体 + 英文 Times New Roman（段首缩进 2 字符、1.5 倍行距、段前 0、段后 6 磅）」。
  ```powershell
  powershell -NoProfile -ExecutionPolicy Bypass -File "<skill_dir>/scripts/export_book.ps1" `
    -BookDir "books/<book-name>" `
    -Format pdf `
    -PdfTemplate classic-book
  ```
  - 支持可选参数 `-Author`、`-AuthorConfigPath`、`-NoCover`、`-NoToc`、`-KeepHtml`、`-BrowserPath`。
  - **PDF 运行时说明**：通过 Windows 原生 Microsoft Edge 或 Google Chrome 无头打印渲染（零 Python/Node/LaTeX 外部依赖）；在受限终端沙箱中执行 PDF 渲染时可能需要使用沙箱外权限运行该单条导出命令。

### 模式 E：传统文化与典故知识库提炼与检索（Extract & Query Knowledge）
当用户希望从 `corpus/` 参考小说中整理中国传统神话、幽冥民俗、山海异兽、道佛法器或圣境地理知识，或在写作时考据典故时执行：
- 阅读流程手册：[传统文化知识库SOP](./references/knowledge-extraction.md)
- 运行母题扫描脚本：[scan_knowledge.ps1](./scripts/scan_knowledge.ps1)（配合公有领域种子词典 [knowledge_seeds.json](./resources/knowledge_seeds.json)）
- 参考空模板：[knowledge-templates/INDEX.md](./resources/knowledge-templates/INDEX.md) 与 [topic-template.md](./resources/knowledge-templates/topic-template.md)
- **四大扩张方式**：① 新语料增量差集（`scan_knowledge.ps1 -KnowledgeDir "knowledge" -NewOnly`，仅考据 `[NEW]` 线索）；② 已有词条谱系拓展（由点及面补全完整家族，每位成员 1 句精简概括特点）；③ 分批将 `[待进一步联网深考]` 升级为 `[已联网考据]`；④ 写作中临时考据在 Phase 5 顺手反哺入库。
- **Research-First 与原创性红线**：**严禁依据小说改编内容建库**！参考小说仅作触发线索点；扫描提取候选名词后必须脱离小说正文，主动通过联网搜索（`search_web`）与权威典籍考据真实历史背景、断代演变（先秦/两汉原貌 vs 后世民俗/二创）、关联体系（由点及面）与史实勘误后再落盘（无法联网时须标 `[待联网考据]`）；产出全部落在工作区私有目录 `knowledge/`。
