# Changelog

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
