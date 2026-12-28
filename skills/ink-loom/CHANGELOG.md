# Changelog

## v0.7.0 (2026-12-28) — 常驻遗忘曲线盲测读者闭环、章节四态事务记忆与跨章博弈沙盒升级
- **常驻盲测读者转正接入闭环（方案 A + 遗忘曲线 + 事务性双区记忆）**：
  - 新增 3 份独立读者记忆模板：`resources/book-templates/reader/{pacing,logic,craft}.md`（落地于 `books/<book>/reader/`），统一采用「永久记忆区（近景 1–3 章 / 中景 4–10 章半衰强化 / 远景 10+ 章残影，软上限 ≤ ~1200 字）+ 暂存记忆区（`### [chNNN]`）」。
  - 确立章节四态生命周期（`draft → linted → reader_reviewed → author_revised → published`）：同步扩展 `resources/book-templates/03-micro/chapter-log.md`「章节状态」列、`references/layers/01-macro.md` 骨架树、`references/layers/03-micro.md` 与 `references/editorial-audit.md`；交互模式仅 `published` 提交永久区（由读者子代理本人产出防剧透污染），全自动生成全书模式每章停在 `reader_reviewed` 并写暂存区，人工修改冲突时主动亮出依据协商。
  - 升级 `scripts/prepare_blind_pack.py`：自动发现 `<book>/reader/*.md` 并过滤 `### [chK]`（`K >= 当章号`），新增 `--mode combined`（常规章 1 代理三视角）/ `--mode parallel`（关键章 3 代理并行）、`--prune-staged-from N`（0 Token 一键清退暂存区不伤永久区）、`--no-reader-memory`、`--reader-dir` 与 `--glossary`。
- **`#4 多人博弈沙盒对戏` 升级为独立于章节的「场次 / 博弈弧」工具 + 修复泄漏 Bug**：
  - 更新 `references/dialogue-sandbox.md`：明确章内局部嵌入、跨多章整弧通跑后按章末钩子切分与 `--state-file` 场间快照续演三种模式。
  - 升级 `scripts/prepare_sandbox.py`：新增 `sanitize_public_anchor()` 彻底剥离 `外在锚点` 中含幕后真相/全知词的括号与分句（修复实测中对手看到 `本人尚不知情` / `实际寿龄` 等泄密问题，并优先支持显式 `- **公开表象**：` 字段），新增 `--arc-name` 与 `--state-file`。
- **回归测试与文档同步**：`verify_skill.py` 新增读者记忆自动发现与暂存过滤、`--mode combined`、`--prune-staged-from`、`public_anchor` 脱敏及 `--state-file` 快照断言；同步更新 `SKILL.md` 及中英文 `README`。

## v0.6.8 (2026-12-28) — 新增两项按需调用实验模块（规范 + 零依赖 Python 隔离脚手架脚本）
- **盲测读者模拟（`references/blind-reader-sim.md` + `scripts/prepare_blind_pack.py`）**：独立按需调用，**不接入默认工作流**。新增零依赖 Python 脚本物理剥离 YAML frontmatter 与 HTML 作者注释，输出独立纯正文阅读包与「连载追更党 / 逻辑考据党 / 人物与质感党」3 类即用只读子代理 Prompt（支持 `--chapters`、`--files`、`--personas`、`--bridge`、`--output`、`--json` 及超 5 章/开篇带桥接告警）。
- **多人博弈沙盒对戏（`references/dialogue-sandbox.md` + `scripts/prepare_sandbox.py`）**：独立按需调用，**不接入默认工作流**。新增零依赖 Python 脚本 0 Token 解析 `01-macro/characters.md`、`02-meso/volNN-beats.md`（含本卷限定配角）与 `02-meso/timeline-state.md`（兼容旧版扁平目录），自动剥离远期剧透字段，支持 `--mode single`（单会话分格沙盒）、`--mode multi`（生成 `director_brief.md` 及物理隔离的 `actor_NN_*.md`，严禁互通他人底牌与防火墙）及 `--static-only`（回测早期章节时跳过会被后期覆盖的动态状态与最新防火墙）。
- **回归测试与文档同步**：`verify_skill.py` 新增两支脚本端到端回归测试（验证 frontmatter/HTML 注释剥离、远期真相剥离及多角色物理零串味）；仅在 `SKILL.md` 文末挂接可选索引区并同步中英文 `README`（未改动 `01-macro.md` / `02-meso.md` / `03-micro.md` / `editorial-audit.md` / `anti-ai-checklist.md`）。

## v0.6.7 (2026-12-28) — 单向信息降维防火墙（近景全通，远景截断）
- **单向信息降维机制（`01-macro.md`、`02-meso.md`、`03-micro.md`）**：确立 `Macro（全书）→ Meso（本卷降维蓝图）→ Micro（执笔本卷）` 信息闸口——中观层负责把**本卷内跨章巧思完整写透**，同时把**跨卷/终局大伏笔截断转译为纯明线落点**；微观层扩大为本卷近景全通（阶段节点概览 + 当章完整细纲 + 可选下章 1–2 句衔接意图），但**写前严禁直读 `01-macro/master-outline.md`、`01-macro/foreshadowing.md` 暗线真相与角色 `[远期剧透区]`**（定稿回写阶段再更新伏笔状态）。
- **模板表里分区（`foreshadowing.md`、`characters.md`、`vol01-beats.md`）**：`foreshadowing.md` 拆分「明线表现」与「暗线真相（宏观/中观私有）」独立列；`characters.md` 新增远期隐藏真相隔离字段并将分卷关系演进表标为 `[远期剧透区 · 微观起草仅读当前卷列]`；`vol01-beats.md` 明确信息降维边界。
- **整卷分会话隔离与去剧透镜头门禁（`03-micro.md`、`anti-ai-checklist.md`、`editorial-audit.md`）**：新增「按整卷分会话隔离（会话 A 宏观+中观排卷 / 会话 B 专职写整卷正文）」可选最佳实践；`anti-ai-checklist.md` 第 8 项与 `editorial-audit.md`（审校简报第 3 项 & 独立审校 `[POLISH]`）新增「叙述者去后见之明 / 剧透镜头」检查，并同步更新 `SKILL.md` 与中英文 `README`。

## v0.6.6 (2026-12-26) — 正文场景分割线 `---` 上下双空行排版硬规与自动拦截
- **排版硬规与脚本拦截（`scripts/style_lint.py`）**：新增 `check_scene_break_spacing()`，跳过顶部 YAML frontmatter 后检查正文中所有场景分割线（`---` / `***` 等）前后是否各留**恰好 2 个空行**，不合规直接报 `[HIGH]`（计入 `HIGH` 与 `NEEDS_REVISION`），并合并输出于 `punctuation_warnings`。
- **回归测试（`scripts/verify_skill.py`）**：`clean_ch` 增加上下各 2 空行的 `---`（断言不误报且跳过 YAML frontmatter），`bad_ch` 增加仅 1 空行的 `---`（断言精确触发 `[HIGH]`）。
- **文档同步**：更新 `SKILL.md`（新增铁律第 6 条）、`references/layers/03-micro.md`、`references/editorial-audit.md`（独立审校 `[BLOCKER]`）及中英文 `README`。

## v0.6.5 (2026-12-26) — 防审校过杀：开篇建制分层、双维删减测试与单场器物节拍弧
- **开篇/新地图建制信息保护（`anti-ai-checklist.md` 第 5 项、`02-meso.md`、`vol01-beats.md`）**：按叙事阶段区分「必要建制科普」（全书前 1–5 章 / 新地图·新体系首入场及细纲可选 `[本章必立建制]`——严禁误删，只优化嵌入载体）与「真正冗余 Info-dump」（脱离冲突写百科、中后段重复常识、无关冷知识堆积）。
- **双维删减测试（`anti-ai-checklist.md` 第 1 项 & `editorial-audit.md`）**：将单维心理信息测试升级为「认知维 + 节奏与场感维」双维豁免（满足任一条即保留），防止把承担对话呼吸停顿（气口）、静动反差或时间流逝感的动作误删。
- **区分「单场器物节拍弧」与「跨章机械打卡」（`anti-ai-checklist.md`、`characters.md`、`03-micro.md`）**：允许并鼓励同一场连续戏内围绕器物随情势递进变化状态（审校仅查物理状态连贯），冷却仅针对跨 3–4 章毫无变化的机械复读。
- **审校「先认功能、再动手术」（`editorial-audit.md` & `SKILL.md`）**：在审校原则、单章《审校核对简报》第 6 项及独立审校子代理 Prompt 模板中显式加入防过杀约束（`[BLOCKER]` 补充器物物理状态矛盾，`[POLISH]` 排除单场气口器物弧与开篇必立建制），并同步更新中英文 `README`。

## v0.6.4 (2026-12-26) — 四档角色生命周期分层与配角立体刻画体系
- **四档角色生命周期分层与活跃/归档迁移**：
  - **`01-macro/characters.md` & `references/layers/01-macro.md`**：拆分「一、全书核心角色」（完整五态卡）与「二、重要配角卡（活跃期 · 跨卷或独占多章）」（6 项中量级卡：外在锚点与职业滤镜 / 核心执念与自洽逻辑 / `顺风体面态 ↔ 破防失态开关` / 非主角向私下切面 / 活跃期三拍曲线 / 动态状态），新增同阵营防撞脸约束，升级「三、次要与已退场/休眠角色索引表」与「四、分卷关系温度与称呼演进表」。
  - **`02-meso/vol01-beats.md` & `references/layers/02-meso.md`**：新增「2. 本卷限定配角速写卡」（仅活在本卷、3–10 章不跨卷，含锚点与职业滤镜 / 独立小算盘 / 单点反差与底线 / 本卷三拍微弧），过场 1–2 章小人物旁挂 1 行快写三元组 `[正忙的事 | 职业滤镜/语感 | 当下小私心]`；拓宽 `[人物显影点]` 支持分配给配角，并补充配角退场切面约束。
  - **`references/layers/03-micro.md`、`references/anti-ai-checklist.md`、`references/editorial-audit.md`**：微观层按需读取当章出场的本卷限定配角速写卡；`anti-ai-checklist.md` 第 4 项新增「配角去工具人三问」（入场打断感 / 非顺从性 / 去名辨人 & 防撞脸）；审校简报第 6 项、独立审校子代理 Prompt 与分卷总复核同步纳入配角抽检及活跃/归档迁移（退场/已故/长休眠折叠 1 行入索引表，写活需返场晋升活跃区）。
- **`style_lint.py` 自动联动当前卷限定配角人名 & 清理注释占位名**：
  - 抽离公共函数 `find_volume_beats_file()`，扩展 `extract_character_names()` 兼容 `### A. 姓名` 字母编号标题，新增 `extract_volume_character_names()` 仅解析当前卷 `volNN-beats.md` 的限定配角区块（支持顶层 `- **姓名**...` 忽略缩进子字段），自动享有错别字近形检测、重复过滤与跨章 `[人物]` 邻域加权且卷间严格隔离。
  - 将 `style_lint.py` 注释中的旧示例人名替换为通用占位名。
- **回归测试与文档同步**：`verify_skill.py` 新增四档角色解析、字母编号重要配角、卷级限定配角错别字/邻域加权与卷间隔离断言；同步更新 `SKILL.md` 及中英文 `README`。

## v0.6.3 (2026-12-26) — 跨章冷却雷达降噪升级（残差白名单 + 人物邻域加权 + 纯 `[INFO]`）
- **大纲与时空账本残差过滤（`scripts/style_lint.py`）**：新增 `extract_scene_whitelist()`，自动从 `02-meso/timeline-state.md`（地点/天气/地理起止/道具列）、当前卷 `02-meso/volNN-beats.md`（标题/POV 与时空/空间动线/加粗词/引号书名号）及章节标题提取预期内场景与活动词汇，使地名、天气与剧情事件词不再挤占口癖雷达。
- **人物邻域加权分流**：跨章雷达新增 `actor_hits` / `actor_ratio` 统计（角色名或人称代词后 12 字窗口），优先置顶 `[人物]` 邻域高频动作/修饰并标注 `[人物]` / `[通用]`。
- **纯 `[INFO]` 审校提示**：跨章冷却雷达不再计入 `MED` / `VERDICT`，避免正常多章连贯戏份被误判为 `NEEDS_REVISION`。
- **文档与测试同步**：更新 `verify_skill.py`（断言 `会议室`/`暴雨` 被残差过滤、`推了推眼镜`/`抿了口咖啡` 被 `[INFO][人物]` 捕获）、`SKILL.md`、`references/layers/03-micro.md` 与 `references/editorial-audit.md`。

## v0.6.2 (2026-12-26) — 四层立体人物刻画与跨题材动态防复读机制
- **宏观层（`01-macro/characters.md` & `references/layers/01-macro.md`）**：核心角色卡新增「情绪五态反应谱」（笃定轻松 / 烦躁不耐 / 软肋被戳 / 真正动怒 / 难得动容）、「世俗反差与非剧情小癖好」、「随身物件出场红线」与「分卷关系温度与称呼演进表」，避免人物数十章原地刷同几个标签。
- **中观层（`02-meso/vol01-beats.md` & `references/layers/02-meso.md`）**：新增每 2–3 章「烟火缝隙节奏」与每章必填 `[人物显影点]`，给性格与情绪留出真实生活戏份槽。
- **微观层（`anti-ai-checklist.md`、`editorial-audit.md`、`references/layers/03-micro.md`）**：确立「情绪外化 5 通道轮换」（反常小选择 / 台词变形 / 注意力偏移 / 主观环境错感 / 克制的肢体动作与新互动道具）与「描写删减测试」；《审校核对简报》新增第 6 项「人物刻画有效性抽检」，并同步升级独立审校子代理 Prompt。
- **静态体检层（`scripts/style_lint.py` · 零单书/单题材硬编码）**：
  - 新增纯动态 **跨章刻画冷却雷达**（`--recent-chapters`，默认回溯同目录前 3 章），自动剔除角色名与世界观专词后揪出连续 3–4 章刷屏的 2–4 字高频短语（无任何硬编码词表，全题材自适应）；
  - 新增通用汉语 **对话情绪标签占比** 语法检测（`>= 6` 段对话且占比 `>= 30%` 报 `MED`），覆盖古风与现代写法。
- **回归测试（`scripts/verify_skill.py`）**：新增现代都市题材跨 4 章动态冷却与对话情绪标签自动化测试，验证零题材过拟合。

## v0.6.1 (2026-12-26) — Python 环境探测与缺失处理策略
- 在 `SKILL.md` 的运行时说明中补充 3 步标准化策略：① 按 `python` → `python3` → `py -3` 顺序探测 Python 3.9+（避开 WindowsApps 空占位符）；② 缺失时停止重试并引导安装或指定已有解释器路径；③ 明确按模式降级边界（模式 C 经同意可暂跳 `style_lint.py` 并显式标注，模式 A/D/E 禁止降级）。

## v0.6.0 (2026-12-26) — 三层物理同构重构（`01-macro/` · `02-meso/` · `03-micro/`）、单向移交契约与中观技法库
- **三层物理同构重构**：将 **Skill 内部文档与模板**、**风格档案（`profiles/<name>/`）** 与 **小说工程（`books/<book>/`）** 全部重构为严格同构的 `01-macro/`（宏观层）、`02-meso/`（中观层）、`03-micro/`（微观层）目录：
  - 新增三份独立层级 SOP：`references/layers/01-macro.md`、`references/layers/02-meso.md`（合并原中观技法库 16 招 + 5 大章末钩子库）、`references/layers/03-micro.md`（起草/体检/审校/精确回写/周期回扫），移除旧扁平 `references/longform-workflow.md` 与 `references/narrative-craft.md`。
  - 确立层间**单向移交契约与最小加载隔离**：宏观层冻结 `01-macro/` 移交包 → 中观层只读消费并产出按卷拆分的 `02-meso/volNN-beats.md` + `timeline-state.md` → 微观层只读当章细纲与硬账本，写后精确跨层回写。
  - 重组 `resources/book-templates/` 为 `01-macro/{bible,characters,master-outline,foreshadowing}.md`、`02-meso/{vol01-beats,timeline-state}.md`、`03-micro/chapter-log.md`。
  - 重组 `references/styles/_template/` 与 `references/presets/balanced-literary/` 为 `01-macro/genre-module.md`、`02-meso/narrative-craft.md`、`03-micro/{style-guide.md, metrics.json, examples/}`。
- **Python 3 跨平台迁移（零第三方依赖）**：将全部 4 个核心脚本从 `.ps1` 迁至纯 Python 3.9+ 标准库（`analyze_corpus.py`、`style_lint.py`、`export_book.py`、`scan_knowledge.py`），原生 UTF-8 中文源码告别 `\uXXXX` 转义，支持 Windows / macOS / Linux 全平台与自动 Chromium/Edge/Chrome 发现；移除旧 `.ps1` 文件。
- **增强 4 项 0-Token 静态体检（`style_lint.py`）**：
  - **标点闭合与排版硬检**：成对中文引号/书名号/括号平衡、混用半角标点检测、连续 6+ 段无动作锚点纯对话警告；
  - **角色错别字/近形串名雷达**：自动推导并读取 `01-macro/characters.md`，检测 3 字角色规范名的近形误写；
  - **局部口癖雷达**：500 字滑动窗口动态检测 2–4 字高频复现短语（自动排除角色名、专有名词与停用词）；
  - **时间与距离数字初筛**：自动对照 `02-meso/timeline-state.md` 标注 `[已入账]` / `[新出现·待核对]`。
- **一键自检脚本与 GitHub Actions CI**：新增 `scripts/verify_skill.py`（编译、JSON Schema、Markdown 断链、过期引用与全链路端到端回归测试）与 `.github/workflows/ci.yml`（`ubuntu-latest` + `windows-latest` 双平台矩阵）。
- **脚本向后兼容升级**：
  - `scripts/export_book.py` 优先解析 `01-macro/bible.md` 与 `03-micro/chapters/`，同时 100% 回退兼容旧版扁平 `00-bible.md` 与 `chapters/`。
  - `scripts/style_lint.py` 传入 `--profile-dir` 时优先解析 `03-micro/metrics.json`，同时回退兼容旧版扁平 `metrics.json`。
- **支持可选本地私藏中观技法 & 全文档同步**：支持工作区可选私有 `ink-loom.craft.local.md`（已 `.gitignore`），规定强剪辑招式连续 3 章不重样、章末钩子连续 2 章不重样；同步更新 `SKILL.md`、`style-extraction.md`、`editorial-audit.md`、`anti-ai-checklist.md`、`knowledge-extraction.md`、`examples/README.md`、`resources/pdf-templates/README.md` 及各处 `README`。

## v0.5.1 (2026-12-26) — 知识库四大扩张体系与增量差集扫描
- **脚本支持增量差集扫描**：`scripts/scan_knowledge.ps1` 新增 `-KnowledgeDir` 与 `-NewOnly` 参数，自动索引已有 `knowledge/01`–`07` 的词条标题与加粗谱系成员名，按 `[NEW]` / `[EXISTS]` 分类输出（JSON 同步返回 `new_count`、`existing_count`、`new_terms`、`existing_terms`），保持纯 ASCII 与无 `-KnowledgeDir` 时的完全向后兼容。
- **成文化四大扩张路径**：在 `references/knowledge-extraction.md`、`SKILL.md` 与 `references/longform-workflow.md`（Phase 5 第 6 步）正式确立：① 新语料增量差集扩张；② 基于已有词条的谱系拓展（1 句/成员精简法）；③ 分批将 `[待进一步联网深考]` 升级为 `[已联网考据]`；④ 写作中临时考据顺手反哺入库。
- **文档同步**：更新 `skills/ink-loom/README.md`、`README.md` 与 `README.zh-CN.md`。

## v0.5.0 (2026-12-26) — 传统文化与典故知识库（Research-First 考据 + 低 Token 按需检索，Mode E）
- **新增母题线索扫描脚本与种子词库**：新增纯 ASCII 脚本 `scripts/scan_knowledge.ps1`（自动识别 UTF-8 / UTF-16 / GB18030，支持单文件或目录递归扫描、`-Json` 与 `-OutputPath`）与公有领域候选母题种子词库 `resources/knowledge_seeds.json`（按传统文化学科通识划分为 7 大通用分档：`01-mythology` 神话、`02-beasts-lore` 瑞兽志怪、`03-religion-thought` 儒释道数术、`04-folklore-calendar` 民俗历法、`05-history-institutions` 史地制度礼器、`06-material-culture` 器物衣食、`07-classics-allusions` 典籍典故）。
- **确立 Research-First 考据建库规范与模板**：新增 `references/knowledge-extraction.md` 及 `resources/knowledge-templates/{INDEX.md,topic-template.md}`——明确**严禁依据小说改编内容建库**（小说仅作触发线索点），必须脱离小说正文后通过联网搜索与权威典籍考据真实历史背景、断代演变（先秦/两汉原貌 vs 后世民俗/二创）、关联体系（由点及面）及史实勘误，采用 5 字段结构并显式标注 `[已联网考据 / 待联网考据]`；同时严格执行「低 Token 按需检索协议」。
- **隐私隔离与文档同步**：在 `.gitignore` 中忽略工作区私有目录 `knowledge/`，同步更新 `SKILL.md`、`references/longform-workflow.md` 与各处 `README`。

## v0.4.1 (2026-12-25) — 热/冷分离经验库、满额淘汰与 0 Token 本地词典
- **热/冷物理分离（恒定低 Token）**：拆分开源模板为 `resources/lessons-template.md`（热文件 `ink-loom.lessons.local.md`，硬上限 15 条单行红线、仅常规写前与审校读取）与 `resources/lessons-cases-template.md`（冷档案 `ink-loom.lessons-cases.local.md`，存完整 `[L-NNN]` 正反例与归档，常规写章严禁通读），彻底避免多本书积累后的 token 膨胀与注意力稀释。
- **题材过滤与满额淘汰**：热红线新增 `[通用]` / `[古风]` / `[现代]` 等题材标签与 `最近` 命中字段，按当前书题材过滤生效；热文件满 15 条后自动将「频次最低且近 2 卷未再复发」的旧条退回冷档案。
- **0 Token 本地词典下沉**：新增 `resources/local-cliches-template.json`；升级 `scripts/style_lint.ps1` 支持自动发现工作区 `ink-loom.cliches.local.json`（或显式 `-LocalClichesPath`）并合并扫描，让固定禁用词与机械口癖由脚本零 token 拦截。
- **隐私隔离与全流程同步**：在 `.gitignore` 中忽略全部本地私有文件（`ink-loom.lessons.local.md`、`ink-loom.lessons-cases.local.md`、`ink-loom.cliches.local.json`），同步更新 `SKILL.md`、`references/longform-workflow.md`、`references/editorial-audit.md` 与各处 `README`。

## v0.4.0 (2026-12-22) — 时空硬账本、顺口度与全维度时空门禁、独立审校闭环与跨章回扫
- **新增时空与状态硬账本模板**：新增 `resources/book-templates/05-timeline-state.md` 作为全书唯一真相源（SSOT），包含时间线与倒计时总表、地理距离与通行耗时基准表、关键道具/信物/交通工具流转表、角色物理状态与信息差防火墙四张硬表。
- **升级 10 项自检清单**：`references/anti-ai-checklist.md` 从 8 项扩展为 10 项，补齐在场人物进出、距离尺度、时间线/耗时、伤势易容/道具消耗连续性、角色信息防火墙、汉语自然朗读顺口度（长定语拆解、主语/代词锚定、语域统一）与「顺口度优先于机械凑指标」铁律。
- **新增独立审校门禁与跨章回扫手册**：新增 `references/editorial-audit.md`，规定每章定稿前须显式产出《审校核对简报》（时间/空间与人物表/道具与信息边界/朗读顺口度 2–5 处挑刺改写），批量连写与关键高潮章优先委派独立只读审校子代理（附可复用 Prompt 模板），并建立每 3–5 章小周期回扫与分卷完结总复核（Phase 6）。
- **增强定量体检脚本与词典**：`resources/ai_cliches.json` 新增 `stiff_translationese`（翻译腔与生硬书面语）分类；`scripts/style_lint.ps1` 新增单分句多层「的」（`>=3`）定语堆叠检测（保持纯 ASCII）与非 JSON 输出末尾的审校门禁提示。
- **全流程文档与模板同步**：更新 `SKILL.md`、`references/longform-workflow.md`、`resources/book-templates/02-outline.md`、`README.md`、`README.zh-CN.md` 与 `skills/ink-loom/README.md`。

## v0.3.1 (2026-12-15) — 分卷章节目录结构（`chapters/volNN/`）
- **分卷目录规范落地**：确立 `books/<book-name>/chapters/volNN/chNNN.md` 的分卷正文目录约定（`vol01`、`vol02`… 按卷归档，章号保持全书顺延），同步更新 `SKILL.md`、`references/longform-workflow.md`、单书模板 `02-outline.md` / `04-chapter-log.md`（新增「卷」列）以及中英文 `README`。
- **递归导出与向后兼容**：升级 `scripts/export_book.ps1`，支持递归扫描 `chapters/` 下全部章节、自动忽略 `README.md`、按卷目录与章号自然序排序，并在章节缺少 `volume:` frontmatter 时根据父目录（如 `vol10` → `第10卷`）自动补全卷名；同时完全向后兼容早期扁平 `chapters/chNNN.md` 工程。

## v0.3.0 (2026-12-12) — 多格式导出（默认 TXT + 可选模板 PDF）
- **多格式导出开关**：`export_book.ps1` 新增 `-Format txt | pdf` 参数，**默认保持 `txt`**（未限定格式时行为 100% 向后兼容）。
- **内置 4 套 PDF 排版模板与视觉样例**：在 `resources/pdf-templates/` 下新增 `classic-book`（默认，A5）、`gufeng-scroll`（A5 宣纸朱砂风）、`modern-clean`（A4 现代极简审稿版）、`mobile-reader`（便携屏读/墨水屏版），并在 `previews/` 下提供 4 张排版样例预览图；`SKILL.md` 规定导出 PDF 时向用户展示样例图供挑选。
- **统一成书版式与本地作者配置**：所有 PDF 模板统一采用极简封面（仅书名 + 作者名）、可跳转超链接目录、分卷独立成页，以及统一的正文排版（中文宋体 + 英文 Times New Roman、首行缩进 2 字符、1.5 倍行距、段前 0、段后 6 磅）；作者名写入工作区本地 `ink-loom.local.json`（不上传远程），缺失时仅初次询问一次并自动保存复用。
- **零外部依赖渲染与模板扩展**：通过 Windows 原生 Microsoft Edge / Google Chrome 无头打印渲染 PDF；支持 `-ListTemplates`、`-PdfTemplate`、`-Author`、`-AuthorConfigPath`、`-NoCover`、`-NoToc`、`-KeepHtml`、`-BrowserPath` 参数及工作区 `templates/pdf/<name>/` 自定义模板自动发现。
- **文档与忽略规则同步**：更新 `SKILL.md`、`README.md`、`README.zh-CN.md`、`skills/ink-loom/README.md` 与 `.gitignore`（补充 `books/*/export/*.pdf` 与 `ink-loom.local.json`）。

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
