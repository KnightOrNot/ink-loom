# Ink Loom（织墨）

[English](./README.md) | 简体中文

面向长篇连载与风格化中文小说创作的 **Antigravity Skill**：从你喜欢的 `.txt` 参考小说中提取量化节奏指纹与叙事技法档案，解耦题材实现跨题材迁移，并提供长篇防遗忘工程、去 AI 味自动体检与多格式整本导出能力（默认 `.txt`，可选模板 `.pdf`）。

---

## 核心特性

1. **语料分析与风格提炼（Mode A）**
   - 自动识别 UTF-8 / UTF-8 BOM / UTF-16 / GBK / GB18030 编码，并支持递归扫描 `corpus/` 子目录。
   - 统计句长/段长分布、短句与长句占比、对话占比及标点密度，并生成分层抽样精读包。
   - **双层解耦设计**：将「叙事视角、句段呼吸感、潜台词技法」（`style-guide.md`）与「题材惯例」（`genre-module.md`）拆分落盘到工作区 `profiles/<name>/`，实现跨题材复用。
2. **长篇连载防遗忘工作流（Mode B & C）**
   - 标准化单书工程：`00-bible.md`（设定集）、`01-characters.md`（动态角色卡）、`02-outline.md`（卷纲/章细纲）、`03-foreshadowing.md`（伏笔账本）、`04-chapter-log.md`（滚动摘要）、`05-timeline-state.md`（时空、距离、道具与信息差防火墙 SSOT），正文按卷组织在 `chapters/volNN/chNNN.md`。
   - 写前强制上下文加载协议 + 默认逐章确认（支持显式指令「连写 N 章」）+ 每 3–5 章跨章回扫与分卷总复核（Phase 6）。
   - 内置**章末钩子 5 大招式库**（余韵留白 / 信息悖论 / 表里变脸 / 轻话藏雷 / 异象起势）、连续两章不重样轮换护栏与定稿前末三段复核门禁。
3. **定量 + 定性双重去 AI 味、时空逻辑与独立审校闭环**
   - **定量**：`style_lint.ps1` + `ai_cliches.json`（自动合并可选本地 `ink-loom.cliches.local.json`）扫描微表情套话、空洞氛围词、书面逻辑拐杖词、翻译腔与生硬书面语、重复段首、均质句长、单分句多层「的」定语堆叠与目标节奏漂移。
   - **定性 & 独立审校**：`anti-ai-checklist.md` 10 项精修准则（去 AI 味、空间拓扑/距离/在场人物进出、时间线/耗时/状态与信息差防火墙、朗读顺口度与防指标反噬）+ `editorial-audit.md`（单章《审校核对简报》、独立只读审校子代理协议、跨章/分卷回扫，以及恒定低 Token 的热/冷分离本地经验库与满额淘汰机制）。
4. **多格式整本导出（Mode D）**
   - **默认 `.txt`**：`export_book.ps1` 未限定格式时默认递归扫描 `chapters/volNN/chNNN.md` 并按自然卷序与章节号合并分章 `.md`（向后兼容扁平 `chapters/chNNN.md`），自动剥离 YAML frontmatter 与行内 Markdown 格式符（同时保留场景分隔线），导出 UTF-8 / UTF-8 BOM / GB18030 `.txt`。
   - **可选模板 `.pdf`**：显式指定 `-Format pdf` 时调用 Windows 原生 Edge/Chrome 无头渲染成书（极简封面仅含书名与本地保存的作者名、可跳转超链接目录、分卷独立成页、正文统一宋体 + Times New Roman、首行缩进 2 字符、1.5 倍行距、段后 6 磅，零 Python/LaTeX 依赖），内置 4 套含样例预览图的模板（`classic-book` 默认 / `gufeng-scroll` / `modern-clean` / `mobile-reader`），并支持工作区 `templates/pdf/<name>/` 自定义模板。
5. **传统文化与典故知识库（Mode E，Research-First 考据驱动）**
   - `scan_knowledge.ps1` + `knowledge_seeds.json` 仅将 `corpus/` 参考小说视作**线索点（非知识依据）**，支持 `-KnowledgeDir` / `-NewOnly` 增量差集扫描；脱离小说正文联网考据真实历史背景、断代演变与史实勘误，并内置「新语料增量差集 / 谱系拓展 / 分批深考升级 / 写作临时考据反哺」四大扩张方式。
   - 落在工作区私有目录 `knowledge/`（轻量 `INDEX.md` + 7 大传统文化学科通识分档 `01-mythology.md`–`07-classics-allusions.md`，已 `.gitignore`），支持跨题材低 Token 按需检索。

---

## 仓库结构

```text
ink-loom/
├── README.md               # 英文说明文档
├── README.zh-CN.md         # 简体中文说明文档
├── LICENSE
├── .gitignore
└── skills/
    └── ink-loom/
        ├── SKILL.md
        ├── README.md
        ├── CHANGELOG.md
        ├── references/
        │   ├── style-extraction.md
        │   ├── longform-workflow.md
        │   ├── anti-ai-checklist.md
        │   ├── editorial-audit.md
        │   ├── knowledge-extraction.md
        │   ├── styles/_template/             # 空白风格档案模板
        │   └── presets/balanced-literary/    # 内置去作者化通用文学预设（开箱可用）
        ├── examples/README.md
        ├── resources/
        │   ├── ai_cliches.json
        │   ├── knowledge_seeds.json          # 公有领域传统母题扫描种子词库
        │   ├── local-cliches-template.json   # 可选本地禁用词正则模板
        │   ├── lessons-template.md           # 热红线模板（<=15 条单行）
        │   ├── lessons-cases-template.md     # 冷档案模板（完整正反例与归档）
        │   ├── knowledge-templates/          # 本地私有 knowledge/ 知识库模板
        │   ├── book-templates/
        │   └── pdf-templates/                # 内置 4 套 PDF 排版模板
        └── scripts/
            ├── analyze_corpus.ps1
            ├── style_lint.ps1
            ├── export_book.ps1
            └── scan_knowledge.ps1
```

> 仓库采用 `skills/ink-loom/` 布局，既可直接作为独立 Skill 安装使用，也兼容后续直接补充 `plugin.json` 升级为 Antigravity Plugin。

---

## 安装方式

克隆本仓库后，按你的使用作用域将 `skills/ink-loom/` 复制到对应目录即可：

- **工作区级安装（推荐用于独立写书仓库）**
  复制到你小说工作区的 `.agents/skills/ink-loom/`
- **全局级安装（Antigravity IDE / 2.0，所有项目可用）**
  复制到 `~/.gemini/config/skills/ink-loom/`
- **Antigravity CLI 全局安装**
  复制到 `~/.gemini/antigravity-cli/skills/ink-loom/`

---

## 推荐创作工作区结构

安装好 Skill 后，在你写小说的工作区保留如下私有目录（不会污染 Skill 本体，升级 Skill 也不会覆盖个人风格）：

```text
MyNovelWorkspace/
├── corpus/                 # 放入你的参考 .txt 小说（建议用 .gitignore 忽略）
├── profiles/               # 从 corpus/ 提炼出的个人风格档案与场景范例
├── books/                  # 正在连载的小说工程与章节稿
├── knowledge/              # 本地传统文化与典故知识库（已 .gitignore，不上传）
├── ink-loom.lessons.local.md       # 本地热红线（<=15 条单行，已 .gitignore）
├── ink-loom.lessons-cases.local.md # 本地冷档案（完整案例，已 .gitignore）
├── ink-loom.cliches.local.json     # 可选本地禁用词正则（已 .gitignore）
└── .agents/skills/ink-loom/
```

> 若暂未准备参考语料，Skill 已内置通用示例预设 `references/presets/balanced-literary/`，可直接开书试用。

---

## 运行环境与快速上手

- **当前脚本运行时**：Windows PowerShell 5.1+（Windows 10/11 原生自带）或 PowerShell 7+，零 Python/Node 外部依赖。

安装完成后，在 Antigravity 对话中直接对 Agent 说：
- 「分析 `corpus/` 下的参考小说，帮我提炼风格档案放到 `profiles/`」
- 「用 `ink-loom` 开一本新书《书名》，绑定 `profiles/<档案名>`（或内置 `balanced-literary`）」
- 「确认第 1 章细纲，起草正文并跑完风格体检」
- 「用 `export_book.ps1` 把 `books/<书名>` 导出」（默认输出 `.txt`） / 「用 `gufeng-scroll` 模板把 `books/<书名>` 导出为 PDF」

---

## License

[MIT](./LICENSE)
