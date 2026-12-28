---
name: ink-loom
description: >-
  Use this skill to extract writing-style profiles from reference .txt novels in
  corpus/, initialize long-form serialized novel projects under books/, draft
  and revise chapters in a target style while suppressing AI writing tics, run
  quantitative style linting, maintain cross-chapter continuity/foreshadowing
  logs, and export finished books to .txt (default) or styled .pdf with templates.
---

# Ink Loom — 三层物理同构长篇小说创作指南

本 Skill 采用**通用创作引擎与个人资产解耦**、**三层物理同构与单向移交（`01-macro/` ↔ `02-meso/` ↔ `03-micro/`）**的双重架构，使宏观设定、中观卷章剪辑与微观造句正文彼此独立、层层移交。覆盖「语料分析 → 宏观立项冻结 → 中观卷章调度 → 微观分章写作/体检/审校 → 精确回写 → 传统文化考据 → 整本多格式导出」全流程。

> **运行时说明**：所有辅助脚本均为零第三方依赖的纯 **Python 3.9+** 标准库脚本（跨 Windows / macOS / Linux），统一通过以下命令调用：
> `python "<script_path>" ...`（macOS / Linux 上也可使用 `python3`）
>
> **Python 环境探测与缺失处理策略**：
> 1. **自动探测可用解释器（避免占位符误判）**：首次调用脚本前，按顺序验证版本号 ≥ 3.9：`python --version` → `python3 --version` → Windows `py -3 --version`（若命中 `Microsoft\WindowsApps` 空占位则跳过继续探测），以首个真正可用的解释器执行脚本（无需硬编码绝对路径）。
> 2. **确认缺失时先引导，不反复撞墙**：若本机确无可用 Python 3.9+，立即停止重试并向用户提供清晰选项——由 Agent 协助安装（Windows 官方安装包 / `winget`、macOS `brew`、Linux 系统包管理器），或由用户指定本机已有解释器路径（如 conda / venv）。
> 3. **按模式区分“可降级”与“必须装”**：
>    - **模式 C（单章写作）**：若用户暂时不想安装 Python，征得同意后可临时跳过 `style_lint.py`，仅执行 [anti-ai-checklist.md](./references/anti-ai-checklist.md) 10 项定性审校与 [editorial-audit.md](./references/editorial-audit.md) 门禁，并在汇报中显式标注「本次未运行定量静态体检」。
>    - **模式 A（语料统计）、模式 D（整本 `.txt`/`.pdf` 导出）、模式 E（大语料母题扫描）**：**禁止**降级让大模型硬算或硬拼整本书，必须先安装好 Python 3.9+ 再执行。

---

## 三层物理同构架构与单向移交契约

Skill 内部模板、个人风格档案（`profiles/<name>/`）与小说工程（`books/<book>/`）统一采用 **`01-macro/`、`02-meso/`、`03-micro/`** 三层物理目录：

| 层级 | 独立 SOP 手册 | 职责与产出（移交包） | 向下移交边界 |
| :--- | :--- | :--- | :--- |
| **宏观层 `01-macro/`** | [01-macro.md](./references/layers/01-macro.md) | 世界观硬规则、角色静态档案与弧线、全书分卷因果链、伏笔总账 → 冻结 `books/<book>/01-macro/` | 不拆逐章细纲、不加载微观文风与范例 |
| **中观层 `02-meso/`** | [02-meso.md](./references/layers/02-meso.md) | 消费宏观移交包并做**信息降维**（本卷巧思写透、远期伏笔仅留纯明线），产出 `volNN-beats.md` 与 `timeline-state.md` | 不加载微观文风/范例，不把全书终局真相透传至 `volNN-beats.md` |
| **微观层 `03-micro/`** | [03-micro.md](./references/layers/03-micro.md) | **近景全通、远景截断**：读本卷节点概览 + 当章与下章衔接意图 + `timeline-state.md` + 微观文风/热红线，起草审校并精确回写 | 写前禁读 `master-outline.md`、`foreshadowing.md` 暗线真相与角色 `[远期剧透区]`；不整库加载 `02-meso.md` |

---

## 路径约定与动态发现规则

- **`<skill_dir>`**：指代本 `SKILL.md` 所在的安装目录（所有内部脚本与文档均相对于 `<skill_dir>` 解析）。
- **风格档案发现优先级**（避免把个人偏好写死在 Skill 内部）：
  1. **优先读取当前工作区 `profiles/<profile-name>/`**：扫描其三层同构目录（`01-macro/genre-module.md`、`02-meso/narrative-craft.md`、`03-micro/{style-guide.md, metrics.json, examples/}`；`style_lint.py` 自动优先读取 `03-micro/metrics.json`，并向后兼容旧版扁平 `metrics.json`）。
  2. **若工作区尚无 `profiles/`**：回退使用内置通用示例预设 [balanced-literary](./references/presets/balanced-literary/03-micro/style-guide.md)（含配套中观技法 [narrative-craft.md](./references/presets/balanced-literary/02-meso/narrative-craft.md) 与场景范例），或引导用户将参考 `.txt` 放入 `corpus/` 后执行模式 A。
- **中观叙事剪辑技法库（通用基座 + 档案专属 + 本地私藏）**：内置 [02-meso.md](./references/layers/02-meso.md)（16 个跨题材卷/章/场次技法 + 5 大章末钩子），可叠加 `<profile_dir>/02-meso/narrative-craft.md` 及可选工作区私有 `ink-loom.craft.local.md`（已 `.gitignore`）；**仅在中观层排卷纲与章细纲时调用**，微观层起草时无需整库加载。
- **个人实战经验库与本地词典（本地私有，恒定低 Token）**：全部 `.gitignore`（**严禁写入 `<skill_dir>` 或上传远程**）：
  - **热文件 `ink-loom.lessons.local.md`**（模板：[lessons-template.md](./resources/lessons-template.md)）：仅存 ≤ 15 条带题材标签的单行红线，微观层写前与常规审校**只读本文件**；
  - **冷档案 `ink-loom.lessons-cases.local.md`**（模板：[lessons-cases-template.md](./resources/lessons-cases-template.md)）：存完整 `[L-NNN]` 正反例与归档，常规写章严禁通读；
  - **0 Token 词典 `ink-loom.cliches.local.json`**（模板：[local-cliches-template.json](./resources/local-cliches-template.json)）：个人禁用词/机械口癖正则，`style_lint.py` 自动合并扫描。
- **传统文化与典故知识库（本地私有，低 Token 按需检索）**：工作区 `knowledge/` 目录（轻量索引 `INDEX.md` + 7 大通用学科分档，已 `.gitignore`）；常规写章严禁全量读取，仅在构思或特定典故考据时先查 `INDEX.md` 再精准读取 1–3 个词条。

---

## 不可妥协的铁律

1. **原创性红线**：从参考文本只学习叙事技法、句段节奏、对话张力与描写颗粒度；**严禁**复刻参考作品的剧情桥段、专有名词、角色姓名或原句复读。
2. **默认逐章确认，按需批量连写**：默认每写完并体检润色好 1 章即停下交付用户审阅；仅当用户明确要求「连写 N 章」时启用批量推进（逐章完整执行加载、起草、体检审校与跨层回写，绝不跳步）。
3. **写后闭环与四态流转强制执行**：任何一章正文写完后，必须依次完成：`style_lint.py` 量化体检（含标点闭合、分割线双空行、错别字、口癖与时空初筛） → [独立审校门禁](./references/editorial-audit.md)（10 项全检，状态置 `linted`） → [常驻盲测读者终检](./references/blind-reader-sim.md)（挂接 `books/<book>/reader/{pacing,logic,craft}.md` 遗忘曲线双区记忆，流程 1 分流精修，状态置 `reader_reviewed`；人工修改冲突须主动商量）→ 同步回写 `03-micro/chapter-log.md`（含四态列）、`02-meso/timeline-state.md`、`01-macro/characters.md`、`01-macro/foreshadowing.md` 与 `reader/*.md`（交互 `published` 写永久区；全自动生成暂存 `reader_reviewed` 写暂存区）。
4. **中观剪辑与章末钩子轮换防腻**：章末钩子（`[余韵留白]`/`[信息悖论]`/`[表里变脸]`/`[轻话藏雷]`/`[异象起势]`）**连续 2 章不得重复**；强中观剪辑招式（`[临界硬切]`/`[结果前置·逆推补因]`/`[侧面烘托·借眼还原]`）**连续 3 章不得重复**，统一记入 `03-micro/chapter-log.md`。
5. **顺口度优先于机械凑指标、防审校过杀 & 阶段性回扫**：严禁为迎合 `style_lint.py` 数字硬切碎句或硬换怪词；定性审校须先认功能再动手术（以「认知 + 节奏气口」双维测试豁免单场器物节拍弧，并保护开篇/新地图必立建制信息）；每写满 3–5 章执行跨章时空回扫，每卷完结后完成分卷总复核再开新卷。
6. **场景分割线排版硬规**：章节正文中的所有场景分割线 `---`（不含文件顶部 YAML frontmatter）**上下必须各留恰好两个空行**，由 `style_lint.py` 自动以 `[HIGH]` 拦截。

---

## 五大工作模式（按需加载对应手册）

### 模式 A：语料分析与风格提炼（Extract / Update Style）
- 阅读流程手册：[风格提炼SOP](./references/style-extraction.md)
- 运行统计与分层抽样脚本：[analyze_corpus.py](./scripts/analyze_corpus.py)
- 参考空模板：[01-macro/genre-module.md](./references/styles/_template/01-macro/genre-module.md)、[02-meso/narrative-craft.md](./references/styles/_template/02-meso/narrative-craft.md)、[03-micro/style-guide.md](./references/styles/_template/03-micro/style-guide.md) 与 [场景范例规范](./examples/README.md)
- 产出落盘至**工作区 `profiles/<profile-name>/{01-macro/, 02-meso/, 03-micro/}`**，**不要**写入 `<skill_dir>`。

### 模式 B：开新书 / 独立分层立项与排卷（Initialize Book）
分两段独立执行，严禁混写：
1. **阶段 1 — 宏观层立项与冻结**：阅读 [01-macro.md](./references/layers/01-macro.md)，从 `<skill_dir>/resources/book-templates/` 复制三层骨架至 `books/<book-name>/`，初始化 `03-micro/chapters/vol01/` 与 `export/`，填充并经用户确认冻结 **`01-macro/`**（[bible.md](./resources/book-templates/01-macro/bible.md)、[characters.md](./resources/book-templates/01-macro/characters.md)（核心角色完整卡 + 活跃期重要配角中量级卡与防撞脸红线）、[master-outline.md](./resources/book-templates/01-macro/master-outline.md)、[foreshadowing.md](./resources/book-templates/01-macro/foreshadowing.md)）。
2. **阶段 2 — 中观层排卷与细纲**：阅读 [02-meso.md](./references/layers/02-meso.md)，只消费冻结后的 `01-macro/` 移交包，填充并确认 **`02-meso/`**（[vol01-beats.md](./resources/book-templates/02-meso/vol01-beats.md)（含「本卷限定配角速写卡」与过场人物快写三元组）与 [timeline-state.md](./resources/book-templates/02-meso/timeline-state.md)）。

### 模式 C：微观层连载写作、审校与回写（Draft, Lint & Sync）
严格按照 [03-micro.md](./references/layers/03-micro.md) 执行：
1. 按最小上下文加载协议（**近景全通、远景截断**）读取 `02-meso/volNN-beats.md` 本卷阶段概览 + 当章完整细纲 + 可选下章衔接意图、`02-meso/timeline-state.md`、公开宏观约束切片（**写前禁读 `master-outline.md`、`foreshadowing.md` 暗线与角色 `[远期剧透区]`**）、`03-micro/chapter-log.md` 近 2–3 条 + 上章末尾 40–80 行、`<profile_dir>/03-micro/style-guide.md` + 1–2 个范例及热文件 `ink-loom.lessons.local.md`（追求物理级 0 结局剧透时建议按整卷另开写作会话）。
2. 起草正文至 `books/<book-name>/03-micro/chapters/volNN/chNNN.md`（旧工程扁平 `chapters/chNNN.md` 仍向后兼容）。
3. 运行量化体检脚本：[style_lint.py](./scripts/style_lint.py)（搭配 [ai_cliches.json](./resources/ai_cliches.json)，自动合并本地 `ink-loom.cliches.local.json`，并自动合并加载 `01-macro/characters.md` 与当前卷 `02-meso/volNN-beats.md` 本卷限定配角人名、`02-meso/timeline-state.md` 及同卷前 3 章做错别字、标点闭合、**场景分割线 `---` 上下双空行硬检**、局部口癖、**残差过滤与 `[人物]` 邻域加权的跨章冷却雷达（纯 `[INFO]`）**、**通用对话情绪标签占比**与时空锚点初筛）。
4. 对照 [anti-ai-checklist.md](./references/anti-ai-checklist.md)（全 10 项）按 [editorial-audit.md](./references/editorial-audit.md) 完成定性润色与《审校核对简报》（进入 **`linted`**），再按 [blind-reader-sim.md](./references/blind-reader-sim.md) 调用 `prepare_blind_pack.py` 执行常驻盲测读者终检（常规章 `--mode combined` 1 代理三视角，关键章 `--mode parallel` 3 代理并行；按流程 1 分流精修进入 **`reader_reviewed`**，全自动生成全书停在此态并写入暂存记忆区）。
5. 精确回写 [chapter-log.md](./resources/book-templates/03-micro/chapter-log.md)（含四态列）、`reader/*.md`（`published` 提交永久区并按遗忘曲线衰减，未发布仅写暂存区；大改旧章用 `--prune-staged-from N` 清退后续暂存）、`02-meso/timeline-state.md`、`01-macro/characters.md`、`01-macro/foreshadowing.md`，按需沉淀本地经验与 `knowledge/` 考据反哺。
6. 每写满 3–5 章执行小周期回扫；每卷完结后完成分卷总复核并锁定基线，再切回 `02-meso.md` 开新卷。

### 模式 D：导出整本（Export Book：默认 `.txt`，可选模板 `.pdf`）
使用 [export_book.py](./scripts/export_book.py)（自动优先解析 `01-macro/bible.md` 与 `03-micro/chapters/volNN/chNNN.md`，并向后兼容旧版扁平 `00-bible.md` 与 `chapters/`）：
- **默认导出 `.txt`**（用户未限定格式时一律走此分支）：
  ```bash
  python "<skill_dir>/scripts/export_book.py" --book-dir "books/<book-name>"
  ```
- **限定导出 `.pdf`（交互确认与版式铁律）**：
  1. **询问模板时附带样例图**：展示 [PDF 模板库与样例](./resources/pdf-templates/README.md) 中各模板预览图（`classic-book` 默认 / `gufeng-scroll` / `modern-clean` / `mobile-reader`，及工作区 `templates/pdf/<name>/`）。
  2. **本地作者名一次性配置（不上传远程）**：读取工作区 `ink-loom.local.json` 的 `author`；若缺失则在选模板时一并询问并传 `--author "<作者名>"` 自动保存。
  3. **统一 PDF 版式**：极简封面（仅书名+作者名）、可跳转超链接目录、分卷独立成页、正文中文宋体 + 英文 Times New Roman（首行缩进 2 字符、1.5 倍行距、段前 0、段后 6 磅）。
  ```bash
  python "<skill_dir>/scripts/export_book.py" \
    --book-dir "books/<book-name>" \
    --format pdf \
    --pdf-template classic-book
  ```
  - 支持 `--encoding`、`--output`、`--author`、`--author-config`、`--no-cover`、`--no-toc`、`--keep-html`、`--browser-path`、`--list-templates`。受限终端沙箱中渲染 PDF 时可能需要沙箱外权限执行该单条命令。

### 模式 E：传统文化与典故知识库提炼与检索（Extract & Query Knowledge）
- 阅读流程手册：[传统文化知识库SOP](./references/knowledge-extraction.md)
- 运行母题扫描脚本：[scan_knowledge.py](./scripts/scan_knowledge.py)（配合 [knowledge_seeds.json](./resources/knowledge_seeds.json)）
- 参考空模板：[knowledge-templates/INDEX.md](./resources/knowledge-templates/INDEX.md) 与 [topic-template.md](./resources/knowledge-templates/topic-template.md)
- **四大扩张方式**：① 新语料增量差集（`--knowledge-dir "knowledge" --new-only`）；② 已有词条谱系拓展（1 句/成员精简概括）；③ 分批升级 `[已联网考据]`；④ 写作临时考据回写反哺。
- **Research-First 红线**：小说仅作触发线索点，严禁依据小说改编建库；必须脱离正文联网检索与典籍考据后再落盘至工作区私有目录 `knowledge/`。

---

## 可选实验工具（按需调用，独立于章节边界）

以下工具仅在用户显式点名要求时触发，**不自动接入**常规流水线（注：「常驻盲测读者模拟」自 `v0.7.0` 起已转正接入模式 C 闭环，详见 [blind-reader-sim.md](./references/blind-reader-sim.md)）：

| 模块 | 文档路径 | 配套脚本（0 Token 隔离打包） | 触发语示例 | 定位说明 |
| :--- | :--- | :--- | :--- | :--- |
| **多人博弈沙盒对戏** | [dialogue-sandbox.md](./references/dialogue-sandbox.md) | [prepare_sandbox.py](./scripts/prepare_sandbox.py) | 「用沙盒对戏先跑一下这场茶席暗战 / 跨两章对质」 | 独立于单章的「场次/博弈弧」工具：自动脱敏 `public_anchor` 与远期剧透，支持章内局部嵌入、跨章整弧通跑切分与 `--state-file` 场间快照续演（含 `--static-only` 回测开关） |
