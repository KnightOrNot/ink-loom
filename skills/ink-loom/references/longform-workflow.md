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
   - `05-timeline-state.md`
   - 并创建 `chapters/vol01/`（按卷建立 `chapters/vol01/`、`chapters/vol02/`… 子目录，正文按全书顺延编号存放于 `chapters/volNN/chNNN.md`）与 `export/` 目录。
2. 明确写入 `00-bible.md`：
   - 绑定的**核心风格档案**：`<profile_dir>/style-guide.md` 与 `<profile_dir>/metrics.json`
   - 是否启用**可选题材模块**：`<profile_dir>/genre-module.md`，或跨档案混搭其他风格目录下的题材模块（如 `profiles/<genre-profile>/genre-module.md`）；纯通用写作或跨题材重写时标为 `无`
3. 与用户对齐世界观硬规则、核心冲突、主要角色卡及全书主线，确认后进入 Phase 2。（若工作区存在 `knowledge/INDEX.md`，构思神系/异兽/法器/民俗仪式时可先查索引并按需取用相关词条，勿全量通读。）

---

## Phase 2：卷纲与章细纲（Volume & Chapter Beats）

1. 在 `02-outline.md` 中拆解全书各卷对应的目录代号（`vol01`、`vol02`…）、阶段目标与关键转折；开启新卷时创建对应的 `chapters/volNN/` 子目录。（涉及新地图、神话原型或传统礼俗时，可先查工作区 `knowledge/INDEX.md` 按关键词取用 1–3 个词条。）
2. 默认在动笔前与用户确认 **1–3 章** 的章细纲（批量模式可一次确认最多 5 章），每章细纲须包含：
   - **本章目标 & 冲突**：主角/视点人物要解决什么问题、遭遇什么阻碍
   - **时间锚点与耗时**：`[时间锚点：日期/时辰 | 距核心事件倒计时 | 本章耗时]`（须与 `05-timeline-state.md` 对齐）
   - **视点人物（POV）与时间/地点**
   - **在场人物清单（含入/退场）**：明确每场开局有谁在场、谁何时入场或退场
   - **场次节拍（2–4 场）**：起承转合及对应情绪变化；凡涉及**室内外切换、门窗阻隔、潜伏对峙或多人动作戏**的场次，须在节拍旁用括号标明空间动线（如 `[空间动线：室内（门未开） → 推门至门槛 → 院内]`），未写到明确越界动作前严禁跨侧描写或使用反向方位词
   - **伏笔动作**：本章节需要埋设、推进或回收的伏笔编号
   - **章末落点/钩子**：明确标注选用的招式标签（见下文 5 大招式库）及具体落点画面

### 章末钩子 5 大招式库与轮换防腻规则

为保证每一章结尾都有“意味深长”或“欲罢不能”的追读张力，同时避免连载几十章后收尾套路化，章末收束统一从以下 5 类招式中选用并记录：

1. **`[余韵留白]`**：情感或日常看似落幕，借一件具体小物件的微变或一声环境声收束，言尽而意未尽。
2. **`[信息悖论]`**：章末翻出一个与前文时间、身份或逻辑矛盾的硬细节，**绝不解释**，直接断章。
3. **`[表里变脸]`**：正面礼数谈妥，在门合上或转身那一刻露出截然相反的眼神、动作或暗令。
4. **`[轻话藏雷]`**：用平淡日常口吻或微笑反问抛出一句颠覆局势的重话，或无解的二选一死局。
5. **`[异象起势]`**：远方突发信号、不速之客叩门，或主角起势迎敌的瞬间骤然卡断。

> **轮换防腻铁律**：动笔前在 `02-outline.md` 标明招式类型，定稿后记入 `04-chapter-log.md`。**连续 2 章不得重复同一招式**，且强反转/强危机钩（`[信息悖论]`/`[轻话藏雷]`/`[异象起势]`）与克制蓄力钩（`[余韵留白]`/`[表里变脸]`）应交替排布，做到张弛有度。

---

## Phase 3：写前上下文加载协议（Pre-Draft Context Protocol）

**严禁凭记忆裸写章节。** 每写第 N 章正文前，必须读取以下上下文：
1. **风格层**：按 `00-bible.md` 绑定的实际路径分别读取核心风格 `style-guide.md`，以及（若启用）对应的 `genre-module.md`（支持核心文风与题材模块来自不同 `profiles/<name>/` 目录）。
2. **设定层**：`00-bible.md` 中与本章相关的世界观规则/禁忌；`02-outline.md` 中的第 N 章细纲。
3. **角色、伏笔与时空硬账本层**：`01-characters.md` 中所有在本章出场或被提及的角色卡（重点核对说话口癖、当前物理位置与关系状态）；`03-foreshadowing.md` 中状态为「未回收/推进中」的条目；以及 `05-timeline-state.md`（**时间线与倒计时、地理距离耗时基准、关键道具/马匹流转、伤势易容与角色信息差防火墙**；若旧工程尚无该文件，建议在开启新卷前先行补建）。
4. **连续性层**：`04-chapter-log.md` 的最近 2–3 章摘要（含最近 2 章使用的**章末钩子类型**，避免连用同款收尾）；以及上一章 `chapters/volNN/ch(N-1).md` 的**末尾 40–80 行**（按 `04-chapter-log.md` 的「卷」列定位，跨卷时读取上一卷末章；旧工程扁平 `chapters/ch(N-1).md` 同样兼容；上一章中段的伤势/道具/退场变更须对照 `05-timeline-state.md` 核实，切勿默认仅靠末尾 40–80 行就能覆盖全章），保证语流、时间线和动作衔接无缝。
5. **范例层（按需加载）**：根据本章最吃重的 1–2 个场景类型，从 `<profile_dir>/examples/` 读取对应的技法范例文件（如 `dialogue.md`、`action-pacing.md`），只学结构与节奏。
6. **个人实战经验层（恒定低 Token，仅读热文件）**：若工作区根目录存在热文件 `ink-loom.lessons.local.md`，写前**仅读取该文件**并按 `[通用]` + 当前书题材标签过滤生效，**严禁通读冷档案 `ink-loom.lessons-cases.local.md`**。

---

## Phase 4：正文起草 → 量化体检 → 定性润色闭环

1. **起草**：按章细纲写入 `books/<book-name>/chapters/volNN/chNNN.md`（建议带简短 YAML frontmatter 记录 `volume`、`chapter`、`title`、`pov`、`status`）。
2. **量化体检**：运行 `style_lint.ps1`（若工作区存在 `ink-loom.cliches.local.json`，脚本会自动合并扫描个人禁用词与口癖，0 token 消耗）：
   ```powershell
   powershell -NoProfile -ExecutionPolicy Bypass -File "<skill_dir>/scripts/style_lint.ps1" `
     -ChapterPath "books/<book-name>/chapters/volNN/chNNN.md" `
     -ProfileDir "<profile_dir>"
   ```
3. **独立审校门禁（10 项全检 + 《审校核对简报》）**：逐条对照 [anti-ai-checklist.md](./anti-ai-checklist.md) 全部 **10 项**（含末三段门禁、空间拓扑/距离/在场人物、时间线/耗时/信息差防火墙、汉语自然顺口度与防指标反噬），并核验工作区 `ink-loom.lessons.local.md`（若存在）中的历史「高频置顶红线」，按 [editorial-audit.md](./editorial-audit.md) 在对话中显式输出本章《审校核对简报》（时间耗时、空间与人物进出、道具与信息边界、朗读顺口度 2–5 处挑刺改写、历史坑点回归与拟沉淀经验）。
   - **批量连写、重大转折章或高潮章**：若环境支持只读子代理委派（如 `invoke_subagent`），优先派发独立只读审校子代理按 `editorial-audit.md` 协议排查 `[BLOCKER]` 与 `[POLISH]`。
   - **顺口度最高原则**：严禁为凑 `style_lint.ps1` 数字硬切碎句或硬换怪词；修复后再次运行 `style_lint.ps1`，确认返回 `PASS`（或全部 `HIGH` 问题清零且核心指标合理）。
   - 注意：只修文风、语病与时空穿帮，不得擅自篡改已确认细纲中的关键剧情事实。

---

## Phase 5：写后记忆同步（Post-Chapter Memory Sync）

正文定稿后，立即更新四份持久化记忆文件：
1. **`04-chapter-log.md`**：追加第 N 章条目（所属卷目录如 `vol01`、章号、标题、字数、故事内时间/地点、核心事件 3–5 句、角色状态/位置变更、伏笔变动、**章末钩子类型**、体检结论）。
2. **`01-characters.md`**：若本章有角色受伤、获得物品、关系破裂/升温、位置大转移或新配角登场，立即更新对应角色状态表。
3. **`03-foreshadowing.md`**：新增本章埋下的伏笔，推进或标红已回收的伏笔。
4. **`05-timeline-state.md`**：同步本章起止日期/时辰、倒计时加减、新增地理距离与通行耗时锚点、关键道具/交通工具流转、伤势易容与角色信息差防火墙。
5. **个人经验沉淀（热/冷分离，私有不上传）**：若本章审校或用户反馈暴露出可跨章/跨书复用的规律，按 [editorial-audit.md](./editorial-audit.md) 第 5 节执行：完整 `[L-NNN]` 正反例写入冷档案 `ink-loom.lessons-cases.local.md`；`频次 >= 2` 或用户强调的规则以单行形式晋升至热文件 `ink-loom.lessons.local.md`（满 15 条执行满额淘汰）；可用正则固定拦截的禁用词/口癖直接写入 `ink-loom.cliches.local.json`（工作区缺失对应文件时自动从 `<skill_dir>/resources/` 模板初始化，严禁写入 `<skill_dir>`）。
6. **`knowledge/` 临时考据反哺（按需，私有不上传）**：若本章细纲或起草阶段曾为剧情真实性临时联网考据了具跨书复用价值的传统制度、礼俗、器物、本草或典故，顺手按 [knowledge-extraction.md](./knowledge-extraction.md) 精简回写至对应 `knowledge/01`–`07` 分档并刷新 `knowledge/INDEX.md`（严禁塞入单书虚构设定）。

---

## Phase 6：阶段性跨章回扫与分卷总复核（Periodic & Volume Sweep）

按 [editorial-audit.md](./editorial-audit.md) 第 4 节执行：
- **小周期回扫（每写满 3–5 章）**：拉通核对近 3–5 章时间递进、倒计时、路程耗时、伤势恢复期、道具归属与信息差边界。
- **分卷总复核（每卷完结后、开新卷前必做）**：整卷拉通校验日历表、地理基准、全角色生死/退场去向、伏笔账目与跨章语感顺口度，**整理热/冷经验库（合并、晋升、满额淘汰与归档）并按需把机械口癖下沉至 `ink-loom.cliches.local.json`**，修正穿帮并锁定卷末基线后再开启下一卷。

---

## 协作节奏与批量连写规则

- **默认模式（逐章确认）**：完成 Phase 3–5 后，向用户汇报本章正文路径、字数、体检结果、《审校核对简报》与关键记忆更新，等待用户反馈或指令「继续下一章」。
- **批量模式（「连写 N 章」）**：仅当用户明确提出时启用。批量推进时，**每一章都必须单独按顺序走完 Phase 3 → Phase 4（含审校门禁，优先派发独立只读审校子代理）→ Phase 5**（先同步第 N 章全部记忆与 `05-timeline-state.md`，再加载上下文写第 N+1 章），全部完成后统一汇总各章摘要、体检与审校结论及伏笔变动交由用户审阅。
