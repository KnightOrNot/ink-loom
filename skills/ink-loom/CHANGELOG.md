# Changelog

## v0.2.4 (2026-12-12) — 边界 Bug 修复、体检误报收敛与文档同步
- **脚本边界修复**：修复 `export_book.ps1` 传入末尾带斜杠目录时导出文件名为空（`.txt`）的问题；修复 `style_lint.ps1` 与 `export_book.ps1` 中中文 `_斜体_` 清理正则因 `.NET \w` 含汉字而失效的问题，并强化多级引用行 `> > ` 清理；在 `analyze_corpus.ps1` 与 `style_lint.ps1` 章节标题正则中补充中文数字 `〇`（`\u3007`），并支持 ASCII 直引号对话统计；统一 `analyze_corpus.ps1` 在无 `.txt` 文件时返回非零退出码 `1`。
- **体检精准度与健壮性**：`style_lint.ps1` 均质句长检查改为记录精确行号（`Lines L...-L...`）并跳过全部为短促句（最大句长 `<15` 字）的快节奏对话/动作连击；补齐空章节 `HIGH` 拦截，以及缺失 `recommended_targets` 报错与 `null` 字段安全判断。
- **`ai_cliches.json` 规则精调**：移除 `"在(无尽的|漫长的)?黑夜中"` 可选修饰导致的「在黑夜中」高危误报；避开古风「三更/五更/打更/更夫/更漏/更深」误报；补齐「空气仿佛在这一刻凝固」与「散发着一种令人窒息的压迫感」漏检。
- **文档同步**：更新 `longform-workflow.md` 以显式支持核心风格档案与题材模块跨 `profiles/` 混搭绑定；同步 `balanced-literary/style-guide.md` 补充 5 类章末钩子招式及轮换要求。

## v0.2.3 (2026-12-11) — 脚本鲁棒性修复、正则精调与中英文文档分离
- **路径与编码兼容**：为 `analyze_corpus.ps1`、`style_lint.ps1`、`export_book.ps1` 增加 `Resolve-FullPath`（修复 `Set-Location`/`Push-Location` 后 `.NET` 相对路径读写错位），并为 PowerShell 7+ 补充 GB18030 代码页注册；`analyze_corpus.ps1` 现支持递归扫描 `corpus/` 子目录，并防止极短文本产生区间倒挂。
- **防误报与防吞文修复**：重写章节标题判定 `Test-IsChapterHeading`，避免把「第一回，他……」「第一节课……」等正常正文当成章节标题丢弃，同时跳过场景分隔线；修复未闭合 YAML frontmatter 吞掉整章正文的问题；`style_lint.ps1` 现对无效 `-ProfileDir`/`-MetricsPath`/`-ClichesPath` 显式报错退出，避免静默 `PASS`。
- **计量与体检精准化**：对话正则改用配对引号分支以支持嵌套引号；均质句长改为 5 句滑动窗口判定（不再误伤阶梯递增节奏）；`ai_cliches.json` 与 `style_lint.ps1` 修复「既然……又不愿更衣」误报、同一行同类别嵌套正则重复计数，以及「她/自己……再也回不去了」漏检；`export_book.ps1` 保护 `***` / `* * *` 场景分隔线不被当作斜体剥离，并补全 `_italic_`、`~~strike~~` 与引用前缀清理。
- **文档与仓库同步**：拆分仓库根目录 `README.md`（纯英文）与 `README.zh-CN.md`（纯简体中文）并添加互链；同步更新 `skills/ink-loom/README.md`、`SKILL.md`、`style-extraction.md`、`styles/_template/style-guide.md`、`longform-workflow.md` 与 `04-chapter-log.md`。

## v0.2.2 (2026-12-11) — 空间站位/视线边界与口语否定词序门禁
- **场次空间动线锚点**：更新 `longform-workflow.md`（Phase 2）与 `02-outline.md`，要求在涉及室内外切换、门窗阻隔或对峙的场景标明 `[空间动线：起点 → 越界动作 → 终点]`。
- **防瞬移与防穿墙特写**：在 `anti-ai-checklist.md` 新增第 7 条，约束封闭室内限知视角不得穿墙细写室外不可见细节，并强制核对内外方位词与物件绑定。
- **汉语口语否定词序复核**：在 `anti-ai-checklist.md` 新增第 8 条，排查 `别 / 不要 / 莫` 等否定词作用域错位及动作因果顺位错误。
- **顶层闭环挂载**：同步更新 `SKILL.md` 写后铁律与 `longform-workflow.md` Phase 4 审查步骤。

## v0.2.1 (2026-12-10) — 章末钩子招式库与轮换防腻机制
- **5 大章末钩子招式库**：在 `longform-workflow.md` 新增 `[余韵留白]`、`[信息悖论]`、`[表里变脸]`、`[轻话藏雷]`、`[异象起势]` 5 类标准化章末落点招式。
- **轮换防腻硬约束**：在 `SKILL.md`、`02-outline.md` 与 `04-chapter-log.md` 中新增「章末钩子类型」记录与连续 2 章不重样规则，并在 `longform-workflow.md` Phase 3 写前加载时自动核对近两章招式。
- **末三段单独复核门禁**：升级 `anti-ai-checklist.md` 第 6 条，强制在定稿前单独检查最后 1–3 段，防止说教总结或把伏笔提前说透。

## v0.2.0 (2026-12-10) — 发布级解耦与正式定名 (`ink-loom`)
- **正式定名**：确定 Skill 名称与唯一标识符为 `ink-loom`（Ink Loom / 织墨）。
- **个人资产与 Skill 引擎彻底分离**：支持将个人提炼的风格档案及场景范例存放在工作区 `profiles/<profile-name>/`，Skill 目录内不再包含任何私人书单、作者名或硬编码风格表，升级或重装 Skill 不会覆盖用户偏好。
- **内置去作者化通用示例预设**：新增 `references/presets/balanced-literary/`（含 `style-guide.md`、`genre-module.md`、`metrics.json` 与 4 份原创场景示范），新用户零配置即可开书写作。
- **全路径可移植重构**：`SKILL.md`、`style-extraction.md`、`longform-workflow.md` 与 `00-bible.md` 改用 `<skill_dir>` 与动态发现规则（优先 `profiles/`，回退内置预设），兼容工作区安装、全局安装与后续 Plugin 打包。
- **脚本增强**：`style_lint.ps1` 新增 `-ProfileDir` 参数，可直接传入风格目录自动定位 `metrics.json`；`analyze_corpus.ps1` 扩展支持常见网文章节标题（如 `☆、第X章`、`===第X节===`、楔子/序章/番外）。
- **发布文档**：新增用户向 `README.md` 与 `CHANGELOG.md`。

## v0.1.0 (2026-12-10) — 初始版本
- 完成 `ink-loom` Skill 基础工作流（语料分析、长篇五件套工程、去 AI 味清单、风格档案模板）。
- 实现零外部依赖的纯 ASCII Windows PowerShell 5.1+ 脚本集：`analyze_corpus.ps1`、`style_lint.ps1`、`export_book.ps1`。
