# Ink Loom

English | [简体中文](./README.zh-CN.md)

An **Antigravity Skill** for extracting writing-style profiles from reference Chinese `.txt` novels, planning and drafting long-form serialized fiction with cross-chapter memory tracking, suppressing AI writing tics via quantitative + qualitative checks, and exporting finished manuscripts to `.txt`.

---

## Key Features

1. **Corpus Analysis & Style Extraction (Mode A)**
   - Automatically detects UTF-8 / UTF-8 BOM / UTF-16 / GBK / GB18030 encodings and recursively scans `corpus/`.
   - Computes sentence/paragraph length distributions, short/long sentence ratios, dialogue character ratios, and punctuation density, then generates stratified sample packs for deep reading.
   - **Two-Layer Decoupled Architecture**: Separates core prose craft (`style-guide.md`: POV, sentence/paragraph rhythm, subtext, sensory focus) from optional genre conventions (`genre-module.md`) under workspace `profiles/<name>/` for cross-genre reuse.
2. **Long-Form Serialization & Anti-Forgetting Workflow (Mode B & C)**
   - Standardized per-book workspace: `00-bible.md` (world bible), `01-characters.md` (dynamic character sheets), `02-outline.md` (volume & chapter beats), `03-foreshadowing.md` (foreshadowing ledger), and `04-chapter-log.md` (rolling chapter summaries).
   - Mandatory pre-draft context loading protocol + chapter-by-chapter confirmation by default (with explicit support for batch drafting `"连写 N 章"`).
   - Built-in **5 Chapter-Ending Hook Patterns** (`[余韵留白]` / `[信息悖论]` / `[表里变脸]` / `[轻话藏雷]` / `[异象起势]`), non-repetition rotation guardrails across consecutive chapters, and a pre-finalization check on the last 1–3 paragraphs.
3. **Quantitative + Qualitative Anti-AI Loop**
   - **Quantitative**: `style_lint.ps1` + `ai_cliches.json` flags overused micro-expressions, empty atmosphere clichés, logical crutch connectors, repetitive paragraph openers, uniform sentence-length streaks, and metric drift against target ranges.
   - **Qualitative**: `anti-ai-checklist.md` 8-point editorial gate (externalizing emotion, breaking symmetrical parallelism, subtext dialogue, anti-info-dump, ending/last-3-paragraphs gate, spatial blocking & line-of-sight boundaries, and spoken Chinese negation word-order review).
4. **Full-Book Export (Mode D)**
   - `export_book.ps1` merges chapter `.md` files in natural numeric order, strips YAML frontmatter and inline Markdown formatting while preserving scene breaks, and exports clean `.txt` in UTF-8, UTF-8 BOM, or GB18030.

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
        │   ├── styles/_template/             # Blank style profile templates
        │   └── presets/balanced-literary/    # Built-in de-authored general preset (ready to use)
        ├── examples/README.md
        ├── resources/
        │   ├── ai_cliches.json
        │   └── book-templates/
        └── scripts/
            ├── analyze_corpus.ps1
            ├── style_lint.ps1
            └── export_book.ps1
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
- `"用 export_book.ps1 把 books/<书名> 导出为 .txt"`

---

## License

[MIT](./LICENSE)
