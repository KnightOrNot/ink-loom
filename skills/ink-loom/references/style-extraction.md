# 语料分析与风格提炼 SOP (`style-extraction.md`)

本流程用于将 `corpus/` 中的任意 `.txt` 参考小说转化为结构化、可复用的自包含风格档案，并落盘到**工作区 `profiles/<profile-name>/`**（与 Skill 本体彻底分离，便于后续升级 Skill 而不覆盖个人风格配置）。

> **路径约定**：下文中的 `<skill_dir>` 指代 `SKILL.md` 所在的 Skill 安装目录。

## 第一步：运行语料统计与分层抽样

在工作区根目录执行（将抽样临时包输出到会话 scratch 目录，不要污染 `corpus/`、`profiles/` 或 `books/`）：

```bash
python "<skill_dir>/scripts/analyze_corpus.py" \
  --input-path "corpus" \
  --output-json "<scratch_dir>/corpus_metrics.json" \
  --samples-dir "<scratch_dir>/samples" \
  --sample-chars 3500
```

脚本会自动识别 BOM / UTF-8 / UTF-16 / GBK / GB18030 编码，计算：
- 总章节数、有效字符数、段落/句长分布（min / p25 / median / p75 / p90 / mean）
- 短句占比（≤12字）、长句占比（≥35字）、短段占比（≤30字）、长段占比（≥120字）
- 对话字符占比、含对话段落占比、每千字标点密度
- 为 `style_lint.py` 生成 `recommended_targets` 量化区间
- 为每本 `.txt` 生成一份分层抽样包（开篇、20%、50%、对话密度最高窗口、80%）。

## 第二步：多书风格一致性判断

阅读 `<scratch_dir>/corpus_metrics.json` 中各书的统计指标，并对照每本抽样包的前几段：
1. **如果多本书在句段节奏、叙事距离与语言质感上高度一致**：提炼为一套统一的默认风格档案（例如 `default` 或与用户商定命名）。
2. **如果多本书存在明显流派/文风差异**（如一本冷峻短句写实、一本细腻长句群像），或各有所长：向用户汇报量化与质感差异，确认是拆分为多个可切换风格档案（`profiles/<name-a>/`, `profiles/<name-b>/`），还是额外融合一套综合档案。

## 第三步：七维度深度定性精读

逐份精读 `<scratch_dir>/samples/*.md`，严禁只做空泛形容（如“文笔流畅”“有代入感”），必须落到**可执行的写作规则与反例**上：

1. **叙事视角与距离**：人称、限知边界（是否越权写他人内心）、镜头焦距（贴身主观感官 vs 冷静旁观镜头）。
2. **句式与段落节奏**：结合 `metrics.json` 的真实分位数，总结短句切分触发点、长句推进逻辑、换段习惯（如动作-反应是否强制拆段）。
3. **对话质感与潜台词**：口语化程度、句长、对话标签习惯（直接白描/动作替代“XX说道”/零标签连珠炮）、信息是如何通过“没说出口的部分”传递的。
4. **描写颗粒度与感官偏好**：视觉/听觉/触觉/嗅觉比重、环境描写介入时机（以景衬情 vs 只在动作停顿处补一笔）、比喻密度与意象来源（日常器物/行业术语/自然意象）。
5. **人物塑造与心理呈现**：如何通过习惯动作、决策逻辑、利益权衡与语言口癖立人设；内心独白的占比与克制程度。
6. **情绪张力、留白与反转手法**：冲突蓄势方式、高潮落点是爆发还是冷处理、哪些东西刻意不写透。
7. **章节开篇与章末钩子**：入戏速度（先景/先事/先对话）、章末常见的悬念或情绪余韵形式。

## 第四步：三层物理同构落盘（宏观题材 / 中观叙事 / 微观文风）

在工作区 **`profiles/<profile-name>/`** 下创建自包含三层目录（与 `<skill_dir>/references/styles/_template/` 严格同构）：
1. `01-macro/genre-module.md`（**宏观题材层，可选**，参考 `styles/_template/01-macro/genre-module.md`）：单独收纳题材惯例、爽点循环、冲突模板与世界观展开节奏。未来写其他题材时可关闭或跨档案混搭替换。
2. `02-meso/narrative-craft.md`（**中观叙事层，可选**，参考 `styles/_template/02-meso/narrative-craft.md`）：单独收纳从抽样文本中提炼出的**卷/章/场次剪辑与结构手法**（如临界硬切、结果前置+逆推补因、详略省略习惯、双线切镜偏好），严格去剧情化。
3. `03-micro/metrics.json`（**微观量化基准**）：按 `<skill_dir>/references/styles/_template/03-micro/metrics.json` 精简保留 `profile`、`source_books` 与核定后的 `recommended_targets` 量化目标区间（`style_lint.py` 自动优先读取 `03-micro/metrics.json`）。
4. `03-micro/style-guide.md`（**微观文风层**，参考 `styles/_template/03-micro/style-guide.md`）：只写**跨题材可复用**的造句韵律、句段节奏、感官白描、对话潜台词与禁忌。

## 第五步：提炼按场景分类的技法范例

在工作区 **`profiles/<profile-name>/03-micro/examples/`** 下按场景建立 4 类精选范例（每类 1–2 段**100% 原创**短示范，总字数精简以便写前按需加载）：
- `dialogue.md`（高张力/潜台词对话）
- `atmosphere.md`（环境氛围与感官白描）
- `action-pacing.md`（动作/冲突/节奏加速段落）
- `turning-point-hook.md`（情绪转折与章末钩子）

每条范例必须包含：**【去剧情化技法拆解】** 与 **【可迁移句段骨架】**，严禁复刻参考作品原句、人名或设定。

## 第六步：试写验收测试（Pilot Calibration）

风格档案落盘后，主动试写 2 个 500–700 字微型测试片段供用户验收：
1. **同题材片段**：验证还原度与韵味。
2. **跨题材片段**（如用相同核心文风写另一题材场景）：验证核心风格层与题材模块成功解耦。

两段试写均须先通过 `style_lint.py`（传 `--profile-dir "profiles/<profile-name>"`）检查并达到 `PASS`，再呈现给用户微调偏差。
