# Ink Loom (`ink-loom`)

面向长篇连载与风格化中文小说创作的 **Antigravity Skill**。支持从你喜欢的 `.txt` 参考小说中提取量化节奏指纹与叙事技法档案，并将其迁移至任意题材的长篇工程中；内置自动化「去 AI 味」量化体检、跨章节记忆账本与多格式整本导出工具（默认 `.txt`，可选模板 `.pdf`）。

## 核心能力

1. **语料分析与风格提炼（Mode A）**
   - 自动识别 UTF-8 / UTF-16 / GBK / GB18030 编码，统计句长/段长分布、对话占比与标点密度，并生成分层精读抽样包。
   - **双层解耦输出**：把「叙事视角、句段呼吸感、潜台词技法」（`style-guide.md`）与「题材套路」（`genre-module.md`）彻底拆开，实现跨题材文风迁移。
2. **长篇连载防遗忘工程（Mode B & C）**
   - 标准化单书六件套：`00-bible.md`（设定集）、`01-characters.md`（动态角色卡）、`02-outline.md`（卷纲/章细纲）、`03-foreshadowing.md`（伏笔账本）、`04-chapter-log.md`（滚动摘要）、`05-timeline-state.md`（时空与状态硬账本 SSOT），正文按卷存放在 `chapters/volNN/chNNN.md`。
   - 写前强制加载上下文协议 + 默认逐章确认（支持显式指令「连写 N 章」）+ 每 3–5 章跨章回扫与分卷总复核（Phase 6）。
3. **双重去 AI 味、时空逻辑与独立审校闭环**
   - 定量：`style_lint.ps1` + `ai_cliches.json`（自动合并可选本地 `ink-loom.cliches.local.json`）检查微表情套话、空洞氛围词、逻辑拐杖词、翻译腔与生硬书面语、重复段首、均质句长、单分句多层「的」定语堆叠与目标节奏漂移。
   - 定性：`anti-ai-checklist.md` 十项精修准则（含末三段门禁、空间拓扑/距离/在场人物、时间线/耗时/信息差防火墙、朗读顺口度与防指标反噬）+ `editorial-audit.md` 审校门禁（《审校核对简报》、独立只读审校子代理协议与本地热/冷分离实战经验库）。
4. **多格式整本导出（Mode D）**
   - **默认 `.txt`**：`export_book.ps1` 未指定 `-Format` 时默认递归扫描 `chapters/volNN/chNNN.md` 并按自然卷序与章节号合并正文（向后兼容扁平 `chapters/chNNN.md`），剥离 YAML frontmatter 与 Markdown 格式符，导出 UTF-8 / UTF-8 BOM / GB18030 `.txt`。
   - **可选模板 `.pdf`**：显式传入 `-Format pdf` 时，调用本机 Edge/Chrome 无头引擎渲染成书（极简封面仅含书名与本地配置的作者名、可跳转超链接目录、分卷独立成页、正文统一宋体 + Times New Roman 1.5 倍行距 / 段后 6 磅），内置 4 套带样例图预览的模板（`classic-book` / `gufeng-scroll` / `modern-clean` / `mobile-reader`），并支持工作区 `templates/pdf/<name>/` 自定义扩展。
5. **传统文化与典故知识库（Mode E，Research-First）**
   - `scan_knowledge.ps1` + `knowledge_seeds.json` 仅从 `corpus/` 提取候选名词**线索点**（支持 `-KnowledgeDir` / `-NewOnly` 增量差集扫描）；脱离小说正文后通过联网检索与权威典籍考据真实历史背景、断代演变、关联体系与史实勘误（严禁把小说改编内容直接写入知识库），并支持谱系拓展、分批深考与写作临时考据反哺四大扩张方式。
   - 产出落在工作区私有目录 `knowledge/`（轻量 `INDEX.md` + 7 大通用传统文化学科分档 `01`–`07`，已 `.gitignore`），写作时先查索引按需取用 1–3 个词条，避免 token 膨胀。

## 推荐工作区布局

```text
YourNovelWorkspace/
├── corpus/                 # [本地私有] 放入喜欢的参考 .txt 小说
├── profiles/               # [本地私有] 提取出的个人风格档案（含 examples/）
├── books/                  # [本地私有] 长篇工程、章节草稿与导出成品
├── knowledge/              # [本地私有] 传统文化与典故知识库（INDEX.md + 主题分档）
├── ink-loom.lessons.local.md       # [本地私有] 热红线（<=15 条单行，恒定低 Token）
├── ink-loom.lessons-cases.local.md # [本地私有] 冷档案（完整正反例与归档，按需检索）
├── ink-loom.cliches.local.json     # [本地私有] 个人禁用词正则（style_lint 自动合并）
└── .agents/skills/ink-loom/     # 本 Skill 本体（或全局安装于 ~/.gemini/config/skills/ink-loom/）
```

> 若暂未放入参考小说，可直接选用内置通用示例预设 `references/presets/balanced-literary/` 起步写书。

## 运行环境要求

- **Windows PowerShell 5.1+ / PowerShell 7+**（Windows 10/11 原生自带，零 Python/Node 依赖；所有 `.ps1` 脚本采用纯 ASCII 源码，通过 `powershell -NoProfile -ExecutionPolicy Bypass -File ...` 调用）。

## 快速开始（直接对 Agent 说）

- **提炼风格**：「分析 `corpus/` 下的参考小说，帮我提炼风格档案放到 `profiles/`」
- **开新书**：「用 `ink-loom` 开一本新书《书名》，绑定 `profiles/<档案名>`（或内置 `balanced-literary`）」
- **推进章节**：「确认第 1 章细纲，起草正文并跑完风格体检」 / 「按已确认细纲连写第 2–4 章」
- **导出成书**：「用 `export_book.ps1` 把 `books/<书名>` 导出」（默认输出 `.txt`） / 「把 `books/<书名>` 用 `gufeng-scroll` 模板导出为 PDF」
