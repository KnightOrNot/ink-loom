# 微观层 SOP：起草、量化体检、独立审校、回写与周期回扫 (`03-micro.md`)

本手册管辖 **Micro 微观层**——只消费中观层交付的**当前第 N 章细纲**与 `02-meso/timeline-state.md`（外加最小宏观约束切片与微观文风），独立完成单章正文起草、定量体检、10 项审校门禁与状态精确回写。

> **路径约定**：`<skill_dir>` 指代 `SKILL.md` 所在的 Skill 安装目录；`<profile_dir>` 优先解析工作区 `profiles/<profile>/`，若无对应个人档案则回退至 `<skill_dir>/references/presets/<profile>/`（如 `balanced-literary`）。

---

## 1. 最小上下文加载协议（严禁凭记忆裸写）

每写第 N 章正文前，**仅按需加载以下最小集合**：
1. **当章中观移交（近景全通 · 保本卷跨章巧思）**：`books/<book>/02-meso/volNN-beats.md` 中的**「1. 本卷中观架构与阶段节点概览」+「当前第 N 章完整细纲」+ 可选「第 N+1 章 1–2 句衔接意图」**（已内含本章剪辑骨架与降维后的伏笔明线指令，**不要**整库读取 `references/layers/02-meso.md`）；若本章有「本卷限定配角」出场，仅顺带读取 `volNN-beats.md` 中该 1–2 位配角的速写卡；以及 `02-meso/timeline-state.md`（时间线、倒计时、地理耗时基准、道具流转、伤势易容与角色信息差防火墙）。
2. **宏观公开约束切片（远景截断 · 禁读终局剧透）**：`01-macro/bible.md` 仅读**公开世界观硬规则与禁忌**（不读终局成长弧线）；`01-macro/characters.md` 仅读本章出场或被提及的核心角色与活跃重要配角的**表层设定、反应谱、当前动态状态与当前卷关系列**（**跳过 `[远期剧透区]` 隐藏真相与未来卷列**）。**写前严禁直接读取 `01-macro/master-outline.md` 与 `01-macro/foreshadowing.md`**（所有伏笔动作全由 `volNN-beats.md` 的降维指令提供；定稿回写阶段再更新 `foreshadowing.md` 状态列）。
3. **连续性层**：`03-micro/chapter-log.md` 的最近 2–3 章摘要（含近 2–3 章的**中观技法 & 章末钩子**防腻核对）；以及上一章 `03-micro/chapters/volNN/ch(N-1).md` 的**末尾 40–80 行**（跨卷时读取上一卷末章；旧工程扁平 `chapters/ch(N-1).md` 同样兼容；上一章中段的伤势/道具变更须对照 `02-meso/timeline-state.md` 核实）。
4. **微观文风与范例层**：`<profile_dir>/03-micro/style-guide.md`（按 `01-macro/bible.md` 绑定路径读取），以及按本章最吃重的 1–2 个场景从 `<profile_dir>/03-micro/examples/` 读取对应技法范例（如 `dialogue.md`、`action-pacing.md`）。
5. **个人实战经验热文件（恒定低 Token）**：若工作区根目录存在 `ink-loom.lessons.local.md`，**仅读取该文件**并按 `[通用]` + 当前书题材标签过滤生效，**严禁通读冷档案 `ink-loom.lessons-cases.local.md`**。

> **层间隔离红线**：
> - 禁止整库加载 `references/layers/02-meso.md`；
> - 禁止加载无关卷的 `volXX-beats.md`；
> - **禁止写前直读 `01-macro/master-outline.md`、`01-macro/foreshadowing.md` 暗线真相与角色 `[远期剧透区]`**（仅在定稿回写时更新伏笔状态）；
> - 禁止擅自篡改中观层已确认的剧情事实或宏观层硬规则（发现矛盾须停下向用户确认并回流上游）。

---

## 2. 正文起草 → 量化体检 → 独立审校 → 常驻盲测读者终检闭环

章节状态按四态推进（同步写入 YAML frontmatter `status:` 与 `03-micro/chapter-log.md`）：
**`draft`** → **`linted`**（`style_lint.py` + `editorial-audit.md`） → **`reader_reviewed`**（常驻盲测读者终检 + 流程 1 分流精修） → **`author_revised`**（笔者人工修改与冲突协商） → **`published`**（终稿冻结，由盲测读者子代理本人提交记忆至 `reader/*.md` 永久区并按遗忘曲线衰减）。

1. **起草（`draft`）**：按当章细纲（含 `[人物显影点]` 及可选 `[本章必立建制]`）写入 `books/<book-name>/03-micro/chapters/volNN/chNNN.md`（建议带简短 YAML frontmatter 记录 `volume`、`chapter`、`title`、`pov`、`status`；章号全书顺延；**正文所有场景分割线 `---` 上下必须各留恰好两个空行**，不含顶部 YAML frontmatter）。起草时对照 `01-macro/characters.md` 核心角色的「情绪五态反应谱」「分卷关系温度表」与活跃重要配角的「顺风↔破防两态 / 非主角切面」，结合本卷限定配角的「独立小算盘 / 职业滤镜」与过场人物快写三元组，轮换使用情绪外化 5 通道（反常小选择 / 台词变形 / 注意力偏移 / 主观环境错感 / 克制的肢体动作与新互动道具；允许单场内承担气口与静动反差的器物节拍弧），避免靠跨章机械重复动作或情绪副词标签凑字数。*(注：若本章包含 2–4 人高张力暗战/谈判戏，可按需调用独立场次工具 [dialogue-sandbox.md](../dialogue-sandbox.md) 先试跑火花再转译嵌入。)*
2. **量化体检**：运行 `style_lint.py`（自动优先读取 `<profile_dir>/03-micro/metrics.json`，兼容旧版扁平 `metrics.json`；自动合并工作区 `ink-loom.cliches.local.json`，并自动合并加载 `01-macro/characters.md` 与当前卷 `02-meso/volNN-beats.md` 的本卷限定配角人名、`02-meso/timeline-state.md` 及同卷前 3 章执行标点闭合、**场景分割线 `---` 上下双空行硬检**、角色错别字、局部口癖、**残差过滤与 `[人物]` 加权的跨章冷却雷达（纯 `[INFO]` 提示）**、**通用对话情绪标签占比**与时空锚点初筛，0 token 消耗）：
   ```bash
   python "<skill_dir>/scripts/style_lint.py" \
     --chapter "books/<book-name>/03-micro/chapters/volNN/chNNN.md" \
     --profile-dir "<profile_dir>"
   ```
3. **独立审校门禁（10 项全检 + 《审校核对简报》 → `linted`）**：
   - 逐条对照 [anti-ai-checklist.md](../anti-ai-checklist.md) 全部 **10 项**（含末三段门禁、空间拓扑/距离/在场人物、时间线/耗时/信息差防火墙、汉语自然顺口度与防指标反噬），遵循**「先认功能、再动手术」防过杀原则**与**双维删减测试（认知维 + 节奏气口维）**，保护开篇建制信息及单场器物节拍弧（仅查物理连贯），并核验热文件 `ink-loom.lessons.local.md` 红线；
   - 按 [editorial-audit.md](../editorial-audit.md) 在对话中显式输出本章《审校核对简报》（时间耗时、空间与人物进出、道具与信息边界、朗读顺口度 2–5 处挑刺改写、历史坑点回归与拟沉淀经验）；
   - **批量连写、重大转折章或高潮章**：若环境支持只读子代理委派（如 `invoke_subagent`），优先派发独立只读审校子代理按 `editorial-audit.md` 协议排查 `[BLOCKER]` 与 `[POLISH]`；
   - **顺口度最高原则**：严禁为凑 `style_lint.py` 数字硬切碎句或硬换怪词；修复后重跑 `style_lint.py`，确认返回 `PASS`（或全部 `HIGH` 清零且核心指标合理），状态置为 `linted`。
4. **常驻盲测读者终检（`linted → reader_reviewed`，人工修改前最后一道检验）**：
   - 按 [blind-reader-sim.md](../blind-reader-sim.md) 运行 `prepare_blind_pack.py --book-dir "books/<book>" --chapters N --personas all`（常规章默认 `--mode combined` 派发 **1 个合体只读子代理**三视角输出；开篇 1–3 章、卷中转折与卷末高潮升级为 `--mode parallel` **3 代理并行**），自动挂载 `books/<book>/reader/{pacing,logic,craft}.md` 中本轮之前的记忆并隔离未发布草稿；
   - **流程 1 编辑分流**：Agent 自动修掉无争议真硬伤与明显重复（修后复跑 `style_lint.py`），保留刻意留白，将审美/节奏争议项随《盲测分流简报》一并交付用户，状态置为 `reader_reviewed`。

---

## 3. 写后记忆同步与跨层回写

正文定稿后，立即精确回写对应层级文件：
1. **`03-micro/chapter-log.md`**（本层）：追加或更新第 N 章条目（所属卷目录如 `vol01`、章号、标题、字数、故事内时间/地点、核心事件 3–5 句、角色状态/位置变更、伏笔变动、**中观技法 & 章末钩子**、体检结论、**章节状态 `linted / reader_reviewed / author_revised / published`**）。
2. **`books/<book>/reader/{pacing,logic,craft}.md`**（事务性读者记忆提交 · **仅限读者子代理本人产出，严禁主会话混入剧透**）：
   - **交互发布模式（进入 `published` 时）**：将本章阅读记忆增量写入「一、永久记忆区」并按遗忘曲线衰减压缩（近景 1–3 章 / 中景 4–10 章半衰强化 / 远景 10+ 章残影），同步清理对应暂存项；
   - **全自动 / 批量生成模式（停在 `reader_reviewed` 时）**：将记忆增量按 `### [chNNN]` 写入「二、暂存记忆区」以维持后续连贯，等待人工审改发布后再转正（大改第 N 章时用 `prepare_blind_pack.py --prune-staged-from N` 一键清退后续暂存记忆）。
3. **`02-meso/timeline-state.md`**（回写中观硬账本）：同步本章起止日期/时辰、倒计时加减、新增地理距离与通行耗时锚点、关键道具/交通工具流转、伤势易容与角色信息差防火墙。
4. **`01-macro/characters.md`**（回写宏观动态列）：更新本章受伤、得物、关系变化、位置转移或新登场配角的动态状态。
5. **`01-macro/foreshadowing.md`**（回写宏观伏笔状态）：新增本章埋下的伏笔，推进或标红已回收的伏笔。
6. **个人经验沉淀（热/冷分离，私有不上传）**：若审校或用户反馈暴露出跨章/跨书规律，按 [editorial-audit.md](../editorial-audit.md) 第 5 节执行：完整 `[L-NNN]` 写入冷档案 `ink-loom.lessons-cases.local.md`；`频次 >= 2` 或用户强调的规则以单行晋升至热文件 `ink-loom.lessons.local.md`（满 15 条执行满额淘汰）；固定禁用词/口癖写入 `ink-loom.cliches.local.json`。
7. **`knowledge/` 临时考据反哺（按需，私有不上传）**：若本章曾临时联网考据了跨书可复用的传统制度、礼俗、器物、本草或典故，顺手按 [knowledge-extraction.md](../knowledge-extraction.md) 回写至 `knowledge/01`–`07` 并刷新 `knowledge/INDEX.md`。

---

## 4. 阶段性跨章回扫与分卷总复核

按 [editorial-audit.md](../editorial-audit.md) 第 4 节执行：
- **小周期回扫（每写满 3–5 章）**：拉通核对近 3–5 章时间递进、倒计时、路程耗时、伤势恢复期、道具归属与信息差边界。
- **分卷总复核（每卷完结后、开新卷前必做）**：整卷拉通校验日历表、地理基准、全角色生死/退场去向（执行**角色生命周期迁移**：已故/退场/长休眠重要配角折叠为 1 行迁入 `01-macro/characters.md` 索引表；写活需返场的本卷限定配角晋升至活跃重要配角区）、伏笔账目与跨章语感顺口度，整理热/冷经验库并按需下沉固定词至 `ink-loom.cliches.local.json`，锁定卷末 `02-meso/timeline-state.md` 基线后再切回 [02-meso.md](./02-meso.md) 开启下一卷。

---

## 5. 协作节奏与批量连写规则

- **默认模式（逐章确认）**：完成本章起草、`linted` 审校、`reader_reviewed` 常驻读者终检与流程 1 分流精修后，向用户汇报正文路径、字数、体检结果、《审校核对简报》、《盲测分流简报》与账本更新，等待用户进入 `author_revised` 人工修改（若用户意见与盲测高光、刚修好的逻辑链或既有读者记忆预期冲突，**Agent 须主动亮出依据一起商量**）；用户拍板定稿后置为 `published` 并正式提交 `reader/*.md` 永久记忆区。
- **批量模式（「连写 N 章」）**：仅当用户明确提出时启用。批量推进时，**每一章都必须单独按顺序走完「加载 → 起草 → `linted` → `reader_reviewed`（记忆写入暂存区） → 跨层回写」**，全部完成后统一汇总各章摘要、体检/审校/盲测分流结论与伏笔变动，待用户审改发布后再转正永久记忆。
- **全自动生成全书模式（仅用户明确授权时启用）**：逐章依序跑通 `draft → linted → reader_reviewed`（全部停留在 `reader_reviewed`，读者记忆统一写入 `reader/*.md` 暂存区、不标 `published`），每卷完结照常执行分卷总复核与暂存记忆遗忘曲线折叠；全书生成完毕后由用户从容阅读人工修改——若大改第 N 章，用 `prepare_blind_pack.py --prune-staged-from N` 清空后续暂存记忆并重测，定稿章节再逐批转正为 `published`。
- **可选最佳实践 · 按整卷分会话隔离（物理防结局剧透）**：若希望写前卷时对全书大结局做到**物理级零认知**，可将「宏观立项 + 中观排卷」放在**会话 A**，冻结 `02-meso/volNN-beats.md` 后**新开会话 B 专职执笔整卷正文**。会话 B 从未接触 `master-outline.md` 与终局讨论，却能连续写完本卷全部章节，完整保留本卷内的跨章巧思与情绪递进。
