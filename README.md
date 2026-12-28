# Ink Loom

English | [简体中文](./README.zh-CN.md)

An **Antigravity Skill** for extracting writing-style profiles from reference Chinese `.txt` novels, managing long-form serialized fiction through a **physically isomorphic three-layer architecture (`01-macro/` → `02-meso/` → `03-micro/`)**, suppressing AI writing tics via quantitative + qualitative checks, and exporting finished manuscripts to `.txt` (default) or styled `.pdf` with selectable templates.

---

## Key Features

1. **Three-Layer Physical Isomorphism & One-Way Handoffs**
   - Skill SOPs/templates, personal style profiles (`profiles/<name>/`), and novel projects (`books/<book>/`) share the exact same physical directories:
     - **`01-macro/` (Macro Layer)**: World bible (`bible.md`), static character sheets & arcs (`characters.md`), full-book causal master outline (`master-outline.md`), foreshadowing ledger (`foreshadowing.md`), and optional genre conventions (`genre-module.md`). Frozen as a handoff package before moving to Meso.
     - **`02-meso/` (Meso Layer)**: Volume-level architecture + per-volume chapter beats (`volNN-beats.md`) acting as an **information-downscaling firewall** (full in-volume craft, surface/secret-separated pure surface hooks for long-range plots), spatio-temporal/distance/prop/information-firewall SSOT (`timeline-state.md`), optional profile craft (`narrative-craft.md`), plus a built-in **16-technique editing library & 5 chapter-ending hooks** (`references/layers/02-meso.md`).
     - **`03-micro/` (Micro Layer)**: **Near-view open, far-view blocked** loading (volume overview + current beat + next-beat cue + SSOT + micro style guide/examples + hot rules; blocks `master-outline.md`, foreshadowing secret column, and character spoiler zones before drafting), drafting under `03-micro/chapters/volNN/chNNN.md`, linting/audit, rolling `chapter-log.md`, and precise cross-layer state write-back.
2. **Corpus Analysis & Style Extraction (Mode A)**
   - Automatically detects UTF-8 / UTF-8 BOM / UTF-16 / GBK / GB18030 encodings and recursively scans `corpus/`.
   - Outputs three-tier decoupled profiles directly under workspace `profiles/<name>/{01-macro/, 02-meso/, 03-micro/}`.
3. **Quantitative + Qualitative Anti-AI, Fluency & Editorial Audit Loop**
   - **Quantitative**: `style_lint.py` (resolves `03-micro/metrics.json` first, backward-compatible with legacy flat `metrics.json`; auto-merges optional local `ink-loom.cliches.local.json` and volume-scoped supporting cast from current `02-meso/volNN-beats.md`) with built-in AI cliché detection, punctuation balance / half-width leakage / unanchored dialogue / **scene-divider double-blank-line checks**, character-name typo radar, 500-char local repetition radar, **genre-agnostic cross-chapter fatigue radar**, **generic Chinese dialogue emotion-tag ratio check**, and timeline/distance anchor pre-check.
   - **Qualitative & Independent Audit**: `anti-ai-checklist.md` 10-point editorial gate (including **four-tier character lifecycle**, **supporting-cast anti-prop checks**, and **anti-over-trimming guards**: opening exposition tiering & dual-axis cognitive/pacing trim test) + `editorial-audit.md` (structured Chapter Audit Brief, independent read-only audit subagent protocol, periodic 3–5 chapter & volume sweeps with character archival/promotion, and constant-token hot/cold local lessons with genre filtering & eviction).
4. **Multi-Format Full-Book Export (Mode D)**
   - **Default `.txt`**: `export_book.py` resolves `01-macro/bible.md` and `03-micro/chapters/` first (100% backward-compatible with legacy `00-bible.md` and flat `chapters/`), exports clean `.txt` in UTF-8, UTF-8 BOM, or GB18030.
   - **Template-Based `.pdf`**: With `--format pdf`, renders print-ready Chinese PDFs via native Edge/Chrome/Chromium headless (minimal title+author cover saved in gitignored `ink-loom.local.json`, clickable TOC, standalone volume pages, Songti + Times New Roman prose). Includes 4 built-in templates with previews (`classic-book`, `gufeng-scroll`, `modern-clean`, `mobile-reader`).
5. **Traditional Cultural Knowledge Base (Mode E, Research-First)**
   - `scan_knowledge.py` + `knowledge_seeds.json` treats `corpus/` strictly as clue sparks (with `--knowledge-dir` / `--new-only` incremental diff scanning); entries are researched externally and stored locally in gitignored `knowledge/` (`INDEX.md` + 7 universal topic files).
6. **Persistent Forgetting-Curve Blind Readers & Chapter Lifecycle (`v0.7.0`)**
   - **Resident Blind Reader Gate** (`references/blind-reader-sim.md` + `scripts/prepare_blind_pack.py`): integrated right before human revision (`linted → reader_reviewed`) with 3 independent memory files under `books/<book>/reader/{pacing,logic,craft}.md`. Separates permanent `published` memory (with forgetting-curve decay: 1–3 ch vivid / 4–10 ch half-life / 10+ ch residue) from staged drafts (`--prune-staged-from N`), supporting `--mode combined` (1 subagent, default) and `--mode parallel` (3 subagents for key chapters), plus full-book auto-drafting.
   - **Optional Scene/Arc Dialogue Sandbox** (`references/dialogue-sandbox.md` + `scripts/prepare_sandbox.py`): chapter-independent intrigue sandbox (intra-chapter embed, multi-chapter arc run, or `--state-file` resumption) with automatic `public_anchor` spoiler sanitization and `--static-only` back-testing.

---

## Repository Structure

```text
ink-loom/
├── README.md
├── README.zh-CN.md
├── LICENSE
├── .gitignore
└── skills/
    └── ink-loom/
        ├── SKILL.md
        ├── README.md
        ├── CHANGELOG.md
        ├── references/
        │   ├── layers/
        │   │   ├── 01-macro.md               # Macro SOP & handoff contract
        │   │   ├── 02-meso.md                # Meso SOP + 16 craft techniques + 5 hooks
        │   │   └── 03-micro.md               # Micro SOP, audit loop & cross-layer sync
        │   ├── style-extraction.md
        │   ├── anti-ai-checklist.md
        │   ├── editorial-audit.md
        │   ├── knowledge-extraction.md
        │   ├── blind-reader-sim.md           # Persistent blind-reader final gate
        │   ├── dialogue-sandbox.md           # Optional: scene/arc dialogue sandbox
        │   ├── styles/_template/             # 01-macro / 02-meso / 03-micro templates
        │   └── presets/balanced-literary/    # De-authored 3-layer general preset
        ├── examples/README.md
        ├── resources/
        │   ├── ai_cliches.json
        │   ├── knowledge_seeds.json
        │   ├── local-cliches-template.json
        │   ├── lessons-template.md
        │   ├── lessons-cases-template.md
        │   ├── knowledge-templates/
        │   ├── book-templates/               # 01-macro / 02-meso / 03-micro / reader templates
        │   └── pdf-templates/
        └── scripts/
            ├── analyze_corpus.py
            ├── style_lint.py
            ├── export_book.py
            ├── scan_knowledge.py
            ├── prepare_blind_pack.py         # Optional: zero-spoiler blind pack builder
            ├── prepare_sandbox.py            # Optional: isolated actor packet slicer
            └── verify_skill.py
```

---

## Installation

Clone this repository and copy `skills/ink-loom/` to:
- **Workspace-level (Recommended)**: `.agents/skills/ink-loom/`
- **Global (Antigravity IDE / 2.0)**: `~/.gemini/config/skills/ink-loom/`
- **Antigravity CLI Global**: `~/.gemini/antigravity-cli/skills/ink-loom/`

---

## Recommended Workspace Layout

```text
MyNovelWorkspace/
├── corpus/                 # Reference .txt novels (gitignored)
├── profiles/<name>/        # 3-layer personal profiles (01-macro / 02-meso / 03-micro)
├── books/<book>/           # 3-layer book projects (01-macro / 02-meso / 03-micro / export)
├── knowledge/              # Local traditional motif knowledge base (gitignored)
├── ink-loom.lessons.local.md       # Local hot rules (<=15 lines, gitignored)
├── ink-loom.lessons-cases.local.md # Local cold case archive (gitignored)
├── ink-loom.cliches.local.json     # Optional local regex cliches (gitignored)
├── ink-loom.craft.local.md         # Optional private meso craft notes (gitignored)
└── .agents/skills/ink-loom/
```

> If you don't have reference texts ready yet, start directly with the built-in general preset `references/presets/balanced-literary/`.

---

## Runtime & Quick Start

- **Script Runtime**: Python 3.9+ (zero third-party dependencies, cross-platform Windows / macOS / Linux).
- **CI / Self-Check**: `python skills/ink-loom/scripts/verify_skill.py` (automatically verified on `ubuntu-latest` + `windows-latest` via GitHub Actions).

Prompt your Antigravity Agent directly:
- `"分析 corpus/ 下的参考小说，帮我提炼风格档案放到 profiles/"`
- `"用 ink-loom 开一本新书《书名》，绑定 profiles/<档案名>（或内置 balanced-literary）"`
- `"确认第 1 章细纲，起草正文并跑完风格体检"`
- `"用 export_book.py 把 books/<书名> 导出"` (defaults to `.txt`) / `"用 gufeng-scroll 模板把 books/<书名> 导出为 PDF"`

---

## License

[MIT](./LICENSE)
