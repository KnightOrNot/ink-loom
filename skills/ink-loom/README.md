# Ink Loom (`ink-loom`)

面向长篇连载与风格化中文小说创作的 **Antigravity Skill**。支持从你喜欢的 `.txt` 参考小说中提取量化节奏指纹与叙事技法档案，并将其迁移至任意题材的长篇工程中；内置自动化「去 AI 味」量化体检、跨章节记忆账本与整本 `.txt` 导出工具。

## 核心能力

1. **语料分析与风格提炼（Mode A）**
   - 自动识别 UTF-8 / UTF-16 / GBK / GB18030 编码，统计句长/段长分布、对话占比与标点密度，并生成分层精读抽样包。
   - **双层解耦输出**：把「叙事视角、句段呼吸感、潜台词技法」（`style-guide.md`）与「题材套路」（`genre-module.md`）彻底拆开，实现跨题材文风迁移。
2. **长篇连载防遗忘工程（Mode B & C）**
   - 标准化单书目录：`00-bible.md`（设定集）、`01-characters.md`（动态角色卡）、`02-outline.md`（卷纲/章细纲）、`03-foreshadowing.md`（伏笔账本）、`04-chapter-log.md`（滚动摘要）。
   - 写前强制加载上下文协议 + 默认逐章确认（支持显式指令「连写 N 章」）。
3. **双重去 AI 味闭环**
   - 定量：`style_lint.ps1` + `ai_cliches.json` 检查微表情套话、空洞氛围词、逻辑拐杖词、重复段首、均质句长与目标节奏漂移。
   - 定性：`anti-ai-checklist.md` 八项人工/模型精修准则（含末三段门禁、空间站位/视线防穿墙与口语否定词序复核）。
4. **整本导出（Mode D）**
   - `export_book.ps1` 按自然章节号合并章节、剥离 YAML frontmatter 与 Markdown 格式符，导出 UTF-8 / UTF-8 BOM / GB18030 `.txt`。

## 推荐工作区布局

```text
YourNovelWorkspace/
├── corpus/                 # [本地私有] 放入喜欢的参考 .txt 小说
├── profiles/               # [本地私有] 提取出的个人风格档案（含 examples/）
├── books/                  # [本地私有] 长篇工程、章节草稿与导出成品
└── .agents/skills/ink-loom/     # 本 Skill 本体（或全局安装于 ~/.gemini/config/skills/ink-loom/）
```

> 若暂未放入参考小说，可直接选用内置通用示例预设 `references/presets/balanced-literary/` 起步写书。

## 运行环境要求

- **Windows PowerShell 5.1+ / PowerShell 7+**（Windows 10/11 原生自带，零 Python/Node 依赖；所有 `.ps1` 脚本采用纯 ASCII 源码，通过 `powershell -NoProfile -ExecutionPolicy Bypass -File ...` 调用）。

## 快速开始（直接对 Agent 说）

- **提炼风格**：「分析 `corpus/` 下的参考小说，帮我提炼风格档案放到 `profiles/`」
- **开新书**：「用 `ink-loom` 开一本新书《书名》，绑定 `profiles/<档案名>`（或内置 `balanced-literary`）」
- **推进章节**：「确认第 1 章细纲，起草正文并跑完风格体检」 / 「按已确认细纲连写第 2–4 章」
- **导出成书**：「用 `export_book.ps1` 把 `books/<书名>` 导出为 `.txt`」
