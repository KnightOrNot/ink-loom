# 宏观层 SOP：全书立项、世界观骨架与主线冻结 (`01-macro.md`)

本手册管辖 **Macro 宏观层**——在单书立项与世界观搭建阶段独立完成全书“顶层契约”，冻结后生成 **`01-macro/` 宏观移交包** 供中观层（[02-meso.md](./02-meso.md)）消费。

> **路径约定**：`<skill_dir>` 指代 `SKILL.md` 所在的 Skill 安装目录；`<profile_dir>` 优先解析工作区 `profiles/<profile>/`，若无对应个人档案则回退至 `<skill_dir>/references/presets/<profile>/`（如 `balanced-literary`）。

---

## 1. 本层输入与层间隔离红线

- **允许加载的输入**：
  1. 用户的核心构想、题材意向、预计体量与更新节奏；
  2. 可选：`<profile_dir>/01-macro/genre-module.md`（支持跨档案混搭，纯通用写作或跨题材重写时标为 `无`）；
  3. 可选：工作区 `knowledge/INDEX.md`（构思神系、异兽、法器、制度或民俗原型时**先查索引**，再按需精准读取 1–3 个词条，严禁全量通读）。
- **层间隔离红线（本层不越界）**：
  - **不**拆解逐章细纲，**不**选用单章剪辑招式或章末钩子；
  - **不**加载 `03-micro/style-guide.md`、`metrics.json` 或 `examples/*.md`（仅在 `01-macro/bible.md` 中登记绑定路径与 2–3 条禁忌摘要）；
  - **不**直接动笔起草正文。

---

## 2. 初始化三层同构工程骨架

在 `books/<book-name>/` 下从 `<skill_dir>/resources/book-templates/` 复制三层同构目录，并创建首卷正文目录与导出目录：

```text
books/<book-name>/
├── 01-macro/                 # 【本层产出 · 宏观移交包】
│   ├── bible.md              # 设定集：三层规范绑定、梗概、世界观硬规则、禁忌
│   ├── characters.md         # 静态角色卡、核心弧线与动态状态表
│   ├── master-outline.md     # 全书分卷因果链、卷简介与终局方向
│   └── foreshadowing.md      # 全书伏笔总账（埋设/推进/回收）
├── 02-meso/                  # 【留空待中观层填充】
│   ├── vol01-beats.md        # 首卷中观架构与逐章细纲模板
│   └── timeline-state.md     # 时空、地理耗时、道具与信息差防火墙（SSOT）
├── 03-micro/                 # 【留空待微观层填充】
│   ├── chapter-log.md        # 滚动章末摘要与体检记录
│   └── chapters/
│       └── vol01/            # 首卷正文目录（按卷分目录，章号全书顺延）
└── export/                   # 整本 .txt / .pdf 导出目录
```

---

## 3. 宏观层独立工作流

1. **三层规范绑定（写入 `01-macro/bible.md`）**：
   - **宏观层（全书题材模块）**：`<profile_dir>/01-macro/genre-module.md`（或 `无`）
   - **中观层（卷/章叙事剪辑）**：`<skill_dir>/references/layers/02-meso.md`（通用 16 技法基座）+ 可选 `<profile_dir>/02-meso/narrative-craft.md` + 可选本地 `ink-loom.craft.local.md`
   - **微观层（造句文风与指标）**：`<profile_dir>/03-micro/style-guide.md` 与 `<profile_dir>/03-micro/metrics.json`
2. **世界观硬规则与势力锚点（`01-macro/bible.md`）**：
   - 确立不可违背的物理/超自然/制度边界、能力代价上限、信息传播限制与本书专属禁忌清单；
   - 建立核心势力与地理锚点表。
3. **角色档案与成长弧线（`01-macro/characters.md`）**：
   - 确立主角、核心对手与重要配角的身份、欲求、弱点、说话口癖、静态关系网与全书成长弧线；
   - **必须补全立体刻画底座**：为核心角色写明 **情绪五态反应谱**（笃定轻松 / 烦躁不耐 / 软肋被戳 / 真正动怒 / 难得动容）、**世俗反差与非剧情小癖好**、**随身物件出场红线**，以及 **分卷关系温度与称呼演进表**（防止写几十章仍只反复刷同几个动作标签；动态状态列供后续微观层回写）。
4. **全书分卷因果链与伏笔总账（`01-macro/master-outline.md` & `01-macro/foreshadowing.md`）**：
   - 在 `master-outline.md` 中只规划全书分卷（`vol01`、`vol02`…）、各卷核心定位、骨牌式因果咬合与终局方向——**严禁在此堆积单章细纲**；
   - 在 `foreshadowing.md` 中登记贯穿全书的核心大伏笔编号（`F-001`…）。

---

## 4. 出口门禁与移交契约（Macro → Meso）

- **冻结条件**：经用户明确确认 `01-macro/bible.md`、`characters.md`、`master-outline.md`、`foreshadowing.md` 无核心设定冲突后，本层产出即视为**冻结的「宏观移交包」**。
- **向下移交**：正式进入 [02-meso.md](./02-meso.md)（中观层），由中观层只读消费本移交包来规划卷纲与逐章细纲。
- **逆向变更规则**：后续中观或微观阶段如确需推翻 `01-macro/` 中已冻结的硬规则或主线大转折，**严禁就地私改**，必须显式回流至本层更新并重新经用户确认。
