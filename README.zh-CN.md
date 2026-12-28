# Ink Loom（织墨）

[English](./README.md) | 简体中文

面向长篇连载与风格化中文小说创作的 **Antigravity Skill**：从你喜欢的 `.txt` 参考小说中提取三层解耦风格档案，并以 **Skill 模板 / 风格档案 / 小说工程三层物理同构架构（`01-macro/` → `02-meso/` → `03-micro/`）** 推进独立分层创作，提供去 AI 味自动体检、独立审校、传统文化考据与多格式整本导出能力（默认 `.txt`，可选模板 `.pdf`）。

---

## 核心特性

1. **三层物理同构与单向移交契约**
   - Skill 文档/模板、个人风格档案（`profiles/<name>/`）与小说工程（`books/<book>/`）统一采用 `01-macro/`、`02-meso/`、`03-micro/` 物理目录：
     - **`01-macro/`（宏观层）**：世界观硬规则（`bible.md`）、角色静态档案与弧线（`characters.md`）、全书分卷因果链（`master-outline.md`）、伏笔总账（`foreshadowing.md`）与可选题材模块（`genre-module.md`）→ 冻结后交付中观层。
     - **`02-meso/`（中观层）**：卷级节奏骨架、按卷拆分的逐章细纲（`volNN-beats.md`，承担**单向信息降维防火墙**：本卷巧思写透、远期伏笔仅留纯明线）、时空硬账本（`timeline-state.md`）、可选档案剪辑偏好（`narrative-craft.md`），叠加内置 **16 招叙事剪辑技法库与 5 大章末钩子**（`references/layers/02-meso.md`）→ 确认后交付微观层。
     - **`03-micro/`（微观层）**：**近景全通、远景截断**加载（本卷阶段概览 + 当章与下章衔接意图 + `timeline-state.md` + 微观文风/范例/热红线；写前禁读终局大纲、伏笔暗线真相与角色远期剧透区），在 `03-micro/chapters/volNN/chNNN.md` 起草、体检、审校，维护 `chapter-log.md` 并精确回写跨层状态。
2. **语料分析与风格提炼（Mode A）**
   - 自动识别 UTF-8 / UTF-8 BOM / UTF-16 / GBK / GB18030 编码并递归扫描 `corpus/`；统计句段分布、对话占比与标点密度，直接生成三层同构的 `profiles/<name>/{01-macro/, 02-meso/, 03-micro/}`。
3. **定量 + 定性双重去 AI 味、时空逻辑与独立审校闭环**
   - **定量**：`style_lint.py`（优先解析 `03-micro/metrics.json`，兼容旧版扁平 `metrics.json`；自动合并可选本地 `ink-loom.cliches.local.json` 与当前卷 `02-meso/volNN-beats.md` 本卷限定配角人名），内置 AI 套话、标点闭合/半角混用/纯对话连击/**场景分割线 `---` 上下双空行硬检**、角色错别字雷达、500 字局部口癖雷达、**纯动态跨章刻画冷却雷达**、**通用对话情绪标签占比**与时空数字初筛。
   - **定性 & 独立审校**：`anti-ai-checklist.md` 10 项精修准则（含**四档角色生命周期分层**、**配角去工具人三问**与**防审校过杀**：开篇建制分层 + 双维删减测试）+ `editorial-audit.md`（单章《审校核对简报》、独立只读审校子代理协议、每 3–5 章小周期回扫与分卷总复核及角色活跃/归档迁移，以及热/冷分离本地经验库）。
4. **多格式整本导出（Mode D）**
   - **默认 `.txt`**：`export_book.py` 优先解析 `01-macro/bible.md` 与 `03-micro/chapters/volNN/chNNN.md`（100% 向后兼容旧版扁平 `00-bible.md` 与 `chapters/`），支持 UTF-8 / UTF-8 BOM / GB18030。
   - **可选模板 `.pdf`**：显式指定 `--format pdf` 时调用本机 Edge/Chrome/Chromium 无头渲染（极简封面、超链接目录、分卷独立成页、宋体 + Times New Roman 1.5 倍行距 / 段后 6 磅），内置 4 套带样例图模板（`classic-book` 默认 / `gufeng-scroll` / `modern-clean` / `mobile-reader`）。
5. **传统文化与典故知识库（Mode E，Research-First 考据驱动）**
   - `scan_knowledge.py` + `knowledge_seeds.json`（支持 `--knowledge-dir` / `--new-only` 增量差集扫描），小说仅作触发线索点，脱离正文联网考据后写入工作区私有目录 `knowledge/`（`INDEX.md` + 7 大通用学科分档 `01`–`07`）。
6. **常驻遗忘曲线盲测读者闭环与跨章博弈沙盒（`v0.7.0`）**
   - **常驻盲测读者终检**（`references/blind-reader-sim.md` + `scripts/prepare_blind_pack.py`）：作为人工修改前最后一道门禁接入闭环（`draft → linted → reader_reviewed → author_revised → published`），在 `books/<book>/reader/{pacing,logic,craft}.md` 维护三份独立读者记忆，物理隔离「永久记忆区（遗忘曲线衰减）+ 暂存记忆区（`--prune-staged-from N` 一键清退）」，支持 `--mode combined`（常规 1 代理三视角）/ `--mode parallel`（关键章 3 代理并行）及全自动生成全书后再回头人工审改。
   - **独立于章节的多人博弈沙盒**（`references/dialogue-sandbox.md` + `scripts/prepare_sandbox.py`）：支持章内局部嵌入、跨多章整弧通跑切分与 `--state-file` 场间快照续演，内置 `public_anchor` 幕后设定自动脱敏与 `--static-only` 回测开关。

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
        │   ├── layers/
        │   │   ├── 01-macro.md               # 宏观层 SOP 与移交契约
        │   │   ├── 02-meso.md                # 中观层 SOP + 16 技法 + 5 钩子
        │   │   └── 03-micro.md               # 微观层 SOP、审校闭环与跨层回写
        │   ├── style-extraction.md
        │   ├── anti-ai-checklist.md
        │   ├── editorial-audit.md
        │   ├── knowledge-extraction.md
        │   ├── blind-reader-sim.md           # 常驻盲测读者终检协议
        │   ├── dialogue-sandbox.md           # 可选按需：独立场次/博弈弧沙盒对戏
        │   ├── styles/_template/             # 01-macro / 02-meso / 03-micro 空模板
        │   └── presets/balanced-literary/    # 内置去作者化三层通用预设
        ├── examples/README.md
        ├── resources/
        │   ├── ai_cliches.json
        │   ├── knowledge_seeds.json
        │   ├── local-cliches-template.json
        │   ├── lessons-template.md
        │   ├── lessons-cases-template.md
        │   ├── knowledge-templates/
        │   ├── book-templates/               # 01-macro / 02-meso / 03-micro / reader 单书模板
        │   └── pdf-templates/
        └── scripts/
            ├── analyze_corpus.py
            ├── style_lint.py
            ├── export_book.py
            ├── scan_knowledge.py
            ├── prepare_blind_pack.py         # 可选按需：盲测去剧透打包脚本
            ├── prepare_sandbox.py            # 可选按需：角色隔离沙盒切片脚本
            └── verify_skill.py
```

---

## 安装方式

克隆本仓库后，将 `skills/ink-loom/` 复制到：
- **工作区级安装（推荐）**：`.agents/skills/ink-loom/`
- **全局级安装（Antigravity IDE / 2.0）**：`~/.gemini/config/skills/ink-loom/`
- **Antigravity CLI 全局安装**：`~/.gemini/antigravity-cli/skills/ink-loom/`

---

## 推荐创作工作区结构

```text
MyNovelWorkspace/
├── corpus/                 # 参考 .txt 小说（已 .gitignore）
├── profiles/<name>/        # 三层个人风格档案（01-macro / 02-meso / 03-micro）
├── books/<book>/           # 三层小说工程（01-macro / 02-meso / 03-micro / export）
├── knowledge/              # 本地传统文化与典故知识库（已 .gitignore）
├── ink-loom.lessons.local.md       # 本地热红线（<=15 条单行，已 .gitignore）
├── ink-loom.lessons-cases.local.md # 本地冷档案（完整案例，已 .gitignore）
├── ink-loom.cliches.local.json     # 可选本地禁用词正则（已 .gitignore）
├── ink-loom.craft.local.md         # 可选本地私藏中观剪辑招式（已 .gitignore）
└── .agents/skills/ink-loom/
```

> 若暂未准备参考语料，可直接使用内置三层通用预设 `references/presets/balanced-literary/` 起步开书。

---

## 运行环境与快速上手

- **当前脚本运行时**：Python 3.9+（零第三方依赖，仅标准库；跨 Windows / macOS / Linux）。
- **一键自检与 CI**：`python skills/ink-loom/scripts/verify_skill.py`（GitHub Actions 自动在 `ubuntu-latest` 与 `windows-latest` 上验证）。

在 Antigravity 对话中直接说：
- 「分析 `corpus/` 下的参考小说，帮我提炼风格档案放到 `profiles/`」
- 「用 `ink-loom` 开一本新书《书名》，绑定 `profiles/<档案名>`（或内置 `balanced-literary`）」
- 「确认第 1 章细纲，起草正文并跑完风格体检」
- 「用 `export_book.py` 把 `books/<书名>` 导出」（默认输出 `.txt`） / 「用 `gufeng-scroll` 模板把 `books/<书名>` 导出为 PDF」

---

## License

[MIT](./LICENSE)
