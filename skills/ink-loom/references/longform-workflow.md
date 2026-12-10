# 长篇连载创作全流程 SOP (`longform-workflow.md`)

适用于十万字以上、几十至上百章的中长篇连载小说工程（`books/<book-name>/`）。

> **路径约定**：下文 `<skill_dir>` 指代 `SKILL.md` 所在的 Skill 安装目录；`<profile_dir>` 优先解析工作区 `profiles/<profile>/`，若无对应个人档案则回退至 `<skill_dir>/references/presets/<profile>/`（如 `balanced-literary`）。

---

## Phase 1：立项与设定（Bible & Setup）

1. 在 `books/<book-name>/` 初始化工程目录，从 `<skill_dir>/resources/book-templates/` 复制：
   - `00-bible.md`
   - `01-characters.md`
   - `02-outline.md`
   - `03-foreshadowing.md`
   - `04-chapter-log.md`
   - 并创建 `chapters/` 与 `export/` 目录。
2. 明确写入 `00-bible.md`：
   - 绑定的**核心风格档案**：`<profile_dir>/style-guide.md` 与 `<profile_dir>/metrics.json`
   - 是否启用**可选题材模块**：`<profile_dir>/genre-module.md`（跨题材写作时标为 `无` 或加载自定义题材规则）
3. 与用户对齐世界观硬规则、核心冲突、主要角色卡及全书主线，确认后进入 Phase 2。

---

## Phase 2：卷纲与章细纲（Volume & Chapter Beats）

1. 在 `02-outline.md` 中拆解当前卷的阶段目标与关键转折。
2. 默认在动笔前与用户确认 **1–3 章** 的章细纲（批量模式可一次确认最多 5 章），每章细纲须包含：
   - **本章目标 & 冲突**：主角/视点人物要解决什么问题、遭遇什么阻碍
   - **视点人物（POV）与时间/地点**
   - **场次节拍（2–4 场）**：起承转合及对应情绪变化
   - **伏笔动作**：本章节需要埋设、推进或回收的伏笔编号
   - **章末落点/钩子**：留白、动作定格或信息反转

---

## Phase 3：写前上下文加载协议（Pre-Draft Context Protocol）

**严禁凭记忆裸写章节。** 每写第 $N$ 章正文前，必须读取以下上下文：
1. **风格层**：`<profile_dir>/style-guide.md`（若启用题材模块，一并读取 `<profile_dir>/genre-module.md`）。
2. **设定层**：`00-bible.md` 中与本章相关的世界观规则/禁忌；`02-outline.md` 中的第 $N$ 章细纲。
3. **角色与伏笔层**：`01-characters.md` 中所有在本章出场或被提及的角色卡（重点核对说话口癖、当前物理位置与关系状态）；`03-foreshadowing.md` 中状态为「未回收/推进中」的条目。
4. **连续性层**：`04-chapter-log.md` 的最近 2–3 章摘要；以及上一章 `chapters/ch(N-1).md` 的**末尾 40–80 行**（或关键转场段落），保证语流、时间线和动作衔接无缝。
5. **范例层（按需加载）**：根据本章最吃重的 1–2 个场景类型，从 `<profile_dir>/examples/` 读取对应的技法范例文件（如 `dialogue.md`、`action-pacing.md`），只学结构与节奏。

---

## Phase 4：正文起草 → 量化体检 → 定性润色闭环

1. **起草**：按章细纲写入 `books/<book-name>/chapters/chNNN.md`（可带简短 YAML frontmatter 记录 `chapter`、`title`、`pov`、`status`）。
2. **量化体检**：运行 `style_lint.ps1`：
   ```powershell
   powershell -NoProfile -ExecutionPolicy Bypass -File "<skill_dir>/scripts/style_lint.ps1" `
     -ChapterPath "books/<book-name>/chapters/chNNN.md" `
     -ProfileDir "<profile_dir>"
   ```
3. **定性审查与重写**：逐条对照 [anti-ai-checklist.md](./anti-ai-checklist.md) 检查整章正文。
   - 若 `style_lint.ps1` 输出 `NEEDS_REVISION` 或存在明显的 AI 腔/风格漂移，**必须直接修改本章正文并再次运行 `style_lint.ps1`**，直到返回 `PASS`（或全部 `HIGH` 问题清零且核心指标进入目标区间）。
   - 注意：只修文风与表达，不得擅自篡改已确认细纲中的关键剧情事实。

---

## Phase 5：写后记忆同步（Post-Chapter Memory Sync）

正文定稿后，立即更新三份持久化记忆文件：
1. **`04-chapter-log.md`**：追加第 $N$ 章条目（字数、故事内时间/地点、核心事件 3–5 句、状态变更、伏笔动作、体检结论）。
2. **`01-characters.md`**：若本章有角色受伤、获得物品、关系破裂/升温、位置大转移或新配角登场，立即更新对应角色状态表。
3. **`03-foreshadowing.md`**：新增本章埋下的伏笔，推进或标红已回收的伏笔。

---

## 协作节奏与批量连写规则

- **默认模式（逐章确认）**：完成 Phase 3–5 后，向用户汇报本章正文路径、字数、体检结果与关键记忆更新，等待用户反馈或指令「继续下一章」。
- **批量模式（「连写 N 章」）**：仅当用户明确提出时启用。批量推进时，**每一章都必须单独按顺序走完 Phase 3 → Phase 4 → Phase 5**（先同步第 $N$ 章记忆，再加载上下文写第 $N+1$ 章），全部完成后统一汇总各章摘要、体检状态与伏笔变动交由用户审阅。
