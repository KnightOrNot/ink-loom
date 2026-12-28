# Ink Loom (`ink-loom`)

面向长篇连载与风格化中文小说创作的 **Antigravity Skill**。采用 **Skill 模板、风格档案（`profiles/`）与小说工程（`books/`）三层物理同构架构**（`01-macro/` ↔ `02-meso/` ↔ `03-micro/`），层与层之间工作独立、通过单向移交包衔接；覆盖语料分析、风格提炼、长篇防遗忘工程、去 AI 味定量/定性体检、独立审校、传统文化考据与多格式整本导出（默认 `.txt`，可选模板 `.pdf`）。

## 核心能力

1. **语料分析与三层风格提炼（Mode A）**
   - 自动识别 UTF-8 / UTF-16 / GBK / GB18030 编码，统计句长/段长分布、对话占比与标点密度，并生成分层精读抽样包。
   - 物理拆分为三层落盘至 `profiles/<name>/`：`01-macro/genre-module.md`（宏观题材）、`02-meso/narrative-craft.md`（中观剪辑）、`03-micro/{style-guide.md, metrics.json, examples/}`（微观文风与范例）。
2. **三层独立工作流与单向移交（Mode B & C）**
   - **`01-macro/` 宏观层**：`bible.md`、`characters.md`、`master-outline.md`、`foreshadowing.md` → 冻结后移交中观层。
   - **`02-meso/` 中观层**：内置 16 招叙事剪辑技法 + 5 大章末钩子，承担**单向信息降维防火墙**（本卷跨章巧思写透、远期伏笔截断为纯明线），按卷拆分产出 `volNN-beats.md` 与时空硬账本 `timeline-state.md` → 确认后移交微观层。
   - **`03-micro/` 微观层**：**近景全通、远景截断**加载本卷概览/当章及下章衔接意图 + 硬账本 + 微观文风（写前禁读终局大纲、伏笔暗线与角色远期剧透区，支持按整卷分会话物理防剧透），完成 `chapters/volNN/chNNN.md` 起草、量化体检、10 项审校与精确跨层回写，并维护 `chapter-log.md`；每 3–5 章小周期回扫，每卷完结总复核。
3. **双重去 AI 味、时空逻辑与独立审校闭环**
   - 定量：`style_lint.py`（优先读取 `03-micro/metrics.json`，兼容旧版 `metrics.json`；自动合并可选本地 `ink-loom.cliches.local.json`），内置 AI 套话、标点闭合/半角混用/纯对话连击/**场景分割线 `---` 上下双空行硬检**、角色错别字雷达（自动合并读取 `01-macro/characters.md` 与当前卷 `02-meso/volNN-beats.md` 本卷限定配角人名）、500 字局部口癖雷达、**纯动态跨章刻画冷却雷达**、**通用对话情绪标签占比**与时空数字初筛（自动对照 `02-meso/timeline-state.md`）。
   - 定性：`anti-ai-checklist.md` 十项精修准则（含**四档角色生命周期分层**、**配角去工具人三问**与**防审校过杀**：开篇建制分层 + 双维删减测试）+ `editorial-audit.md` 审校门禁（《审校核对简报》、独立只读审校子代理协议、分卷角色活跃/归档迁移与本地热/冷分离实战经验库）。
4. **多格式整本导出（Mode D）**
   - `export_book.py` 自动优先解析 `01-macro/bible.md` 与 `03-micro/chapters/volNN/chNNN.md`（100% 向后兼容旧版扁平 `00-bible.md` 与 `chapters/`）。
   - 默认导出 `.txt`（UTF-8 / UTF-8 BOM / GB18030）；显式指定 `--format pdf` 时调用本机 Edge/Chrome/Chromium 无头渲染成书（极简封面、超链接目录、分卷独立成页、宋体 + Times New Roman），内置 4 套带样例图模板。
5. **传统文化与典故知识库（Mode E，Research-First）**
   - `scan_knowledge.py` + `knowledge_seeds.json`（支持 `--knowledge-dir` / `--new-only` 增量差集扫描），脱离小说正文联网考据后落在工作区私有目录 `knowledge/`（`INDEX.md` + 7 大通用学科分档 `01`–`07`），低 Token 按需检索。
6. **常驻遗忘曲线盲测读者闭环与独立博弈沙盒（`v0.7.0`）**
   - **常驻盲测读者终检**（`references/blind-reader-sim.md` + `scripts/prepare_blind_pack.py`）：作为人工修改前最后一道门禁接入闭环（四态 `linted → reader_reviewed → author_revised → published`），`books/<book>/reader/{pacing,logic,craft}.md` 实现「遗忘曲线永久区 + `--prune-staged-from N` 暂存区」，兼容常规 1 代理三视角、关键章 3 代理并行与全自动生成全书。
   - **独立于章节的多人博弈沙盒**（`references/dialogue-sandbox.md` + `scripts/prepare_sandbox.py`）：支持章内局部嵌入、跨章整弧通跑切分与 `--state-file` 场间快照续演，自动脱敏 `public_anchor` 并支持 `--static-only` 回测。

## 推荐工作区布局

```text
YourNovelWorkspace/
├── corpus/                 # [本地私有] 参考 .txt 小说
├── profiles/<name>/        # [本地私有] 三层风格档案（01-macro / 02-meso / 03-micro）
├── books/<book>/           # [本地私有] 三层小说工程（01-macro / 02-meso / 03-micro / export）
├── knowledge/              # [本地私有] 传统文化与典故知识库
├── ink-loom.lessons.local.md       # [本地私有] 热红线（<=15 条单行）
├── ink-loom.lessons-cases.local.md # [本地私有] 冷档案（完整正反例与归档）
├── ink-loom.cliches.local.json     # [本地私有] 个人禁用词正则（style_lint 自动合并）
├── ink-loom.craft.local.md         # [本地私有] 个人私藏中观叙事剪辑招式（可选）
└── .agents/skills/ink-loom/        # 本 Skill 本体
```

> 若暂未放入参考小说，可直接选用内置通用预设 `references/presets/balanced-literary/` 起步写书。

## 运行环境要求

- **Python 3.9+**（零第三方依赖，仅使用标准库；跨 Windows / macOS / Linux）。
- 一键自检：`python scripts/verify_skill.py`。

## 快速开始（直接对 Agent 说）

- **提炼风格**：「分析 `corpus/` 下的参考小说，帮我提炼风格档案放到 `profiles/`」
- **开新书**：「用 `ink-loom` 开一本新书《书名》，绑定 `profiles/<档案名>`（或内置 `balanced-literary`）」
- **推进章节**：「确认第 1 章细纲，起草正文并跑完风格体检」 / 「按已确认细纲连写第 2–4 章」
- **导出成书**：「用 `export_book.py` 把 `books/<书名>` 导出」（默认输出 `.txt`） / 「把 `books/<书名>` 用 `gufeng-scroll` 模板导出为 PDF」
