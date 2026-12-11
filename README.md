# Ink Loom (织墨)

An **Antigravity Skill** for extracting writing-style profiles from reference Chinese `.txt` novels, planning and drafting long-form serialized fiction with cross-chapter memory tracking, suppressing AI writing tics via quantitative + qualitative checks, and exporting finished manuscripts to `.txt`.

面向长篇连载与风格化中文小说创作的 **Antigravity Skill**：从你喜欢的 `.txt` 参考小说中提取量化节奏指纹与叙事技法档案，解耦题材实现跨题材迁移，并提供长篇防遗忘工程、去 AI 味自动体检与整本 `.txt` 导出能力。

---

## 核心特性

1. **语料分析与风格提炼（Mode A）**
   - 自动识别 UTF-8 / UTF-8 BOM / UTF-16 / GBK / GB18030 编码。
   - 统计句长/段长分布、短句与长句占比、对话占比及标点密度，并生成分层抽样精读包。
   - **双层解耦设计**：将「叙事视角、句段呼吸感、潜台词技法」（`style-guide.md`）与「题材惯例」（`genre-module.md`）拆分落盘到工作区 `profiles/<name>/`，实现跨题材复用。
2. **长篇连载防遗忘工作流（Mode B & C）**
   - 标准化单书工程：`00-bible.md`（设定集）、`01-characters.md`（动态角色卡）、`02-outline.md`（卷纲/章细纲）、`03-foreshadowing.md`（伏笔账本）、`04-chapter-log.md`（滚动摘要）。
   - 写前强制上下文加载协议 + 默认逐章确认（支持显式指令「连写 N 章」）。
   - 内置**章末钩子 5 大招式库**（余韵留白/信息悖论/表里变脸/轻话藏雷/异象起势）、连续两章不重样轮换护栏与定稿前末三段复核门禁。
3. **定量 + 定性双重去 AI 味闭环**
   - 定量：`style_lint.ps1` + `ai_cliches.json` 扫描微表情套话、空洞氛围词、书面逻辑拐杖词、重复段首、均质句长与目标节奏漂移。
   - 定性：`anti-ai-checklist.md` 8 项精修准则（情绪外化、破除排比、对话潜台词、禁章末说教、末三段门禁、空间站位/视线防穿墙与口语否定词序复核）。
4. **整本导出（Mode D）**
   - `export_book.ps1` 按自然章节号合并分章 `.md`，自动剥离 YAML frontmatter 与 Markdown 格式符，导出 UTF-8 / UTF-8 BOM / GB18030 `.txt`。

---

## 仓库结构

```text
ink-loom/
├── README.md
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
        │   ├── styles/_template/             # 空白风格档案模板
        │   └── presets/balanced-literary/    # 内置去作者化通用文学预设（开箱可用）
        ├── examples/README.md
        ├── resources/
        │   ├── ai_cliches.json
        │   └── book-templates/
        └── scripts/
            ├── analyze_corpus.ps1
            ├── style_lint.ps1
            └── export_book.ps1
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
└── .agents/skills/ink-loom/
```

> 若暂未准备参考语料，Skill 已内置通用示例预设 `references/presets/balanced-literary/`，可直接开书试用。

---

## 运行环境与快速上手

- **当前脚本运行时**：Windows PowerShell 5.1+（Windows 10/11 原生自带，零 Python/Node 外部依赖；跨平台脚本支持已在后续路线图中）。

安装完成后，在 Antigravity 对话中直接对 Agent 说：
- 「分析 `corpus/` 下的参考小说，帮我提炼风格档案放到 `profiles/`」
- 「用 `ink-loom` 开一本新书《书名》，绑定 `profiles/<档案名>`（或内置 `balanced-literary`）」
- 「确认第 1 章细纲，起草正文并跑完风格体检」
- 「用 `export_book.ps1` 把 `books/<书名>` 导出为 `.txt`」

---

## License

[MIT](./LICENSE)
