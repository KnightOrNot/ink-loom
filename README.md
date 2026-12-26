# Ink Loom

English | [简体中文](./README.zh-CN.md)

An **Antigravity Skill** for extracting writing-style profiles from reference Chinese `.txt` novels, planning and drafting long-form serialized fiction with cross-chapter memory tracking, suppressing AI writing tics via quantitative + qualitative checks, and exporting finished manuscripts to `.txt` (default) or styled `.pdf` with selectable templates.

---

## Key Features

1. **Corpus Analysis & Style Extraction (Mode A)**
   - Automatically detects UTF-8 / UTF-8 BOM / UTF-16 / GBK / GB18030 encodings and recursively scans `corpus/`.
   - Computes sentence/paragraph length distributions, short/long sentence ratios, dialogue character ratios, and punctuation density, then generates stratified sample packs for deep reading.
   - **Two-Layer Decoupled Architecture**: Separates core prose craft (`style-guide.md`: POV, sentence/paragraph rhythm, subtext, sensory focus) from optional genre conventions (`genre-module.md`) under workspace `profiles/<name>/` for cross-genre reuse.
2. **Long-Form Serialization & Anti-Forgetting Workflow (Mode B & C)**
   - Standardized per-book workspace: `00-bible.md` (world bible), `01-characters.md` (dynamic character sheets), `02-outline.md` (volume & chapter beats), `03-foreshadowing.md` (foreshadowing ledger), `04-chapter-log.md` (rolling chapter summaries), `05-timeline-state.md` (spatio-temporal, distance, prop & information-firewall SSOT), and volume-organized chapters under `chapters/volNN/chNNN.md`.
   - Mandatory pre-draft context loading protocol + chapter-by-chapter confirmation by default (with explicit support for batch drafting `"连写 N 章"`) + periodic 3–5 chapter sweeps and end-of-volume audits (Phase 6).
   - Built-in **5 Chapter-Ending Hook Patterns** (`[余韵留白]` / `[信息悖论]` / `[表里变脸]` / `[轻话藏雷]` / `[异象起势]`), non-repetition rotation guardrails across consecutive chapters, and a pre-finalization check on the last 1–3 paragraphs.
3. **Quantitative + Qualitative Anti-AI, Fluency & Editorial Audit Loop**
   - **Quantitative**: `style_lint.ps1` + `ai_cliches.json` (auto-merges optional local `ink-loom.cliches.local.json`) flags overused micro-expressions, empty atmosphere clichés, logical crutch connectors, stiff translationese, repetitive paragraph openers, uniform sentence-length streaks, dense nested `的` modifier stacks, and metric drift against target ranges.
   - **Qualitative & Independent Audit**: `anti-ai-checklist.md` 10-point editorial gate (anti-AI craft, spatial topology/distance/cast tracking, timeline/travel/state & information-firewall continuity, Chinese read-aloud fluency, and anti-metric-gaming) + `editorial-audit.md` (structured Chapter Audit Brief, independent read-only audit subagent protocol, cross-chapter/volume sweeps, and constant-token hot/cold local lessons with genre filtering & eviction).
4. **Multi-Format Full-Book Export (Mode D)**
   - **Default `.txt`**: Without `-Format`, `export_book.ps1` recursively scans `chapters/volNN/chNNN.md` in natural volume and chapter order (backward-compatible with flat `chapters/chNNN.md`), strips YAML frontmatter and inline Markdown formatting while preserving scene breaks, and exports clean `.txt` in UTF-8, UTF-8 BOM, or GB18030.
   - **Template-Based `.pdf`**: With `-Format pdf`, renders print-ready Chinese PDFs via native Windows Edge/Chrome headless (`--print-to-pdf`, zero Python/LaTeX dependencies) featuring a minimal title+author cover (persisted locally in gitignored `ink-loom.local.json`), clickable hyperlinked TOC, standalone volume divider pages, and unified Songti + Times New Roman prose (`1.5` line-height, `2em` indent, `6pt` paragraph spacing). Includes 4 built-in templates with visual previews (`classic-book` default, `gufeng-scroll`, `modern-clean`, `mobile-reader`) plus custom workspace templates under `templates/pdf/<name>/`.
5. **Traditional Cultural Knowledge Base (Mode E, Research-First)**
   - `scan_knowledge.ps1` + `knowledge_seeds.json` treats `corpus/` novels strictly as **clue sparks** (with `-KnowledgeDir` / `-NewOnly` incremental diff scanning); entries are built via external web/classical research and expanded through four workflows: new-corpus diffs, family-lineage expansion, batch deep-research upgrades, and write-time backfill.
   - Stored locally in gitignored `knowledge/` with a lightweight `INDEX.md` and 7 universal Chinese cultural/historical topic files (`01-mythology.md` .. `07-classics-allusions.md`) for cross-genre, low-token on-demand lookup.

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
        │   ├── style-extraction.md
        │   ├── longform-workflow.md
        │   ├── anti-ai-checklist.md
        │   ├── editorial-audit.md
        │   ├── knowledge-extraction.md
        │   ├── styles/_template/             # Blank style profile templates
        │   └── presets/balanced-literary/    # Built-in de-authored general preset (ready to use)
        ├── examples/README.md
        ├── resources/
        │   ├── ai_cliches.json
        │   ├── knowledge_seeds.json          # Public-domain traditional motif seed terms
        │   ├── local-cliches-template.json   # Optional local regex ban-list template
        │   ├── lessons-template.md           # Hot rules template (<=15 one-line rules)
        │   ├── lessons-cases-template.md     # Cold archive template (full cases)
        │   ├── knowledge-templates/          # Templates for local knowledge/ library
        │   ├── book-templates/
        │   └── pdf-templates/                # Built-in PDF layout templates (4 presets)
        └── scripts/
            ├── analyze_corpus.ps1
            ├── style_lint.ps1
            ├── export_book.ps1
            └── scan_knowledge.ps1
```

> The repository uses the `skills/ink-loom/` layout so it works out of the box as a standalone Skill and remains ready to be packaged as an Antigravity Plugin by adding a `plugin.json`.

---

## Installation

Clone this repository and copy `skills/ink-loom/` to the scope you prefer:

- **Workspace-level (Recommended for a dedicated novel project)**
  Copy to `.agents/skills/ink-loom/` in your novel workspace.
- **Global (Antigravity IDE / 2.0, available across all projects)**
  Copy to `~/.gemini/config/skills/ink-loom/`.
- **Antigravity CLI Global**
  Copy to `~/.gemini/antigravity-cli/skills/ink-loom/`.

---

## Recommended Workspace Layout

Keep your personal corpora, extracted style profiles, and book manuscripts inside your novel workspace (separate from the Skill directory so future Skill updates never overwrite your preferences):

```text
MyNovelWorkspace/
├── corpus/                 # Reference .txt novels (recommended to .gitignore)
├── profiles/               # Extracted personal style profiles & scene examples
├── books/                  # Serialized book projects and chapter drafts
├── knowledge/              # Local traditional motif knowledge base (gitignored)
├── ink-loom.lessons.local.md       # Local hot rules (<=15 lines, gitignored)
├── ink-loom.lessons-cases.local.md # Local cold case archive (gitignored)
├── ink-loom.cliches.local.json     # Optional local regex cliches (gitignored)
└── .agents/skills/ink-loom/
```

> If you don't have reference texts ready yet, start directly with the built-in general preset `references/presets/balanced-literary/`.

---

## Runtime & Quick Start

- **Script Runtime**: Windows PowerShell 5.1+ (built into Windows 10/11) or PowerShell 7+, with zero external Python/Node dependencies.

Once installed, prompt your Antigravity Agent directly (in Chinese or English):
- `"分析 corpus/ 下的参考小说，帮我提炼风格档案放到 profiles/"`
- `"用 ink-loom 开一本新书《书名》，绑定 profiles/<档案名>（或内置 balanced-literary）"`
- `"确认第 1 章细纲，起草正文并跑完风格体检"`
- `"用 export_book.ps1 把 books/<书名> 导出"` (defaults to `.txt`) / `"用 gufeng-scroll 模板把 books/<书名> 导出为 PDF"`

---

## License

[MIT](./LICENSE)
