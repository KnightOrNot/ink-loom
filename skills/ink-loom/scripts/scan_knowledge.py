#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Scan reference .txt novel(s) for public-domain traditional Chinese cultural motifs.

Zero third-party dependencies (Python 3.9+ standard library only).
Auto-detects UTF-8 BOM, UTF-16 LE/BE, strict UTF-8, and GB18030 encodings.
Supports incremental diffing against an existing knowledge/ directory (--knowledge-dir / --new-only).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Dict, List, Tuple

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

HEADING_RE = re.compile(r"^##\s+([^\r\n]+)", re.MULTILINE)
BOLD_RE = re.compile(r"\*\*([^*\r\n]{1,40})\*\*")


def read_text_auto(file_path: Path) -> Tuple[str, str]:
    data = file_path.read_bytes()
    if not data:
        return "", "empty"
    if data.startswith(b"\xef\xbb\xbf"):
        return data[3:].decode("utf-8", errors="replace"), "utf8bom"
    if data.startswith(b"\xff\xfe"):
        return data[2:].decode("utf-16-le", errors="replace"), "utf16le"
    if data.startswith(b"\xfe\xff"):
        return data[2:].decode("utf-16-be", errors="replace"), "utf16be"
    try:
        return data.decode("utf-8", errors="strict"), "utf8"
    except UnicodeDecodeError:
        return data.decode("gb18030", errors="replace"), "gb18030"


def read_utf8(file_path: Path) -> str:
    return file_path.read_text(encoding="utf-8-sig")


def write_utf8_no_bom(file_path: Path, content: str) -> None:
    file_path.parent.mkdir(parents=True, exist_ok=True)
    file_path.write_text(content, encoding="utf-8", newline="\n")


def build_existing_knowledge_index(knowledge_dir: Path) -> Tuple[int, str]:
    k_files = sorted(
        (p for p in knowledge_dir.iterdir() if p.is_file() and p.suffix.lower() == ".md" and p.name.lower() != "index.md"),
        key=lambda p: p.name.lower(),
    )
    chunks: List[str] = []
    for kf in k_files:
        raw = read_utf8(kf)
        chunks.extend(HEADING_RE.findall(raw))
        chunks.extend(BOLD_RE.findall(raw))
    return len(k_files), "\n".join(chunks)


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Scan reference .txt novel(s) for public-domain traditional Chinese cultural motifs."
    )
    parser.add_argument("--corpus", required=True, help="Path to a .txt file or corpus directory")
    parser.add_argument("--seeds", default="", help="Optional path to knowledge_seeds.json")
    parser.add_argument("--knowledge-dir", default="", help="Optional existing knowledge/ directory for diffing")
    parser.add_argument("--new-only", action="store_true", help="Show only [NEW] terms not yet in knowledge/")
    parser.add_argument("--min-count", type=int, default=1, help="Minimum occurrence count (default: 1)")
    parser.add_argument("--top-per-category", type=int, default=40, help="Max terms displayed per category (default: 40)")
    parser.add_argument("--output", default="", help="Optional output file path")
    parser.add_argument("--json", action="store_true", help="Output JSON instead of Markdown")
    args = parser.parse_args(argv)

    corpus_path = Path(args.corpus).resolve()
    if not corpus_path.exists():
        print(f"ERROR: CorpusPath not found: {corpus_path}", file=sys.stderr)
        return 1

    if args.seeds:
        seeds_path = Path(args.seeds).resolve()
    else:
        seeds_path = (Path(__file__).resolve().parent / ".." / "resources" / "knowledge_seeds.json").resolve()
    if not seeds_path.is_file():
        print(f"ERROR: SeedsPath not found: {seeds_path}", file=sys.stderr)
        return 1

    has_knowledge_dir = False
    resolved_knowledge_dir = ""
    knowledge_file_count = 0
    existing_index_text = ""
    if args.knowledge_dir:
        k_path = Path(args.knowledge_dir).resolve()
        if not k_path.is_dir():
            print(f"ERROR: KnowledgeDir not found: {k_path}", file=sys.stderr)
            return 1
        has_knowledge_dir = True
        resolved_knowledge_dir = str(k_path)
        knowledge_file_count, existing_index_text = build_existing_knowledge_index(k_path)

    if corpus_path.is_dir():
        target_files = sorted(
            (p for p in corpus_path.rglob("*") if p.is_file() and p.suffix.lower() == ".txt"),
            key=lambda p: str(p).lower(),
        )
    else:
        target_files = [corpus_path]

    if not target_files:
        print(f"ERROR: No .txt files found in: {corpus_path}", file=sys.stderr)
        return 1

    seeds_obj = json.loads(read_utf8(seeds_path))
    categories = seeds_obj.get("categories")
    if not isinstance(categories, list):
        print(f"ERROR: Invalid seeds file (missing categories): {seeds_path}", file=sys.stderr)
        return 1

    file_summaries: List[Dict] = []
    combined_parts: List[str] = []
    total_chars = 0
    for tf in target_files:
        text, enc = read_text_auto(tf)
        total_chars += len(text)
        file_summaries.append({"name": tf.name, "encoding": enc, "chars": len(text)})
        combined_parts.append(text)
    full_text = "\n".join(combined_parts)

    cat_results: List[Dict] = []
    for cat in categories:
        seen = set()
        hits: List[Dict] = []
        for raw_term in cat.get("terms") or []:
            term = str(raw_term).strip()
            if not term or term in seen:
                continue
            seen.add(term)
            count = full_text.count(term)
            if count >= args.min_count:
                is_existing = has_knowledge_dir and (term in existing_index_text)
                hits.append({"term": term, "count": count, "exists": is_existing})

        hits.sort(key=lambda h: (-h["count"], h["term"]))
        all_new = [h for h in hits if not h["exists"]]
        all_existing = [h for h in hits if h["exists"]]

        limit = args.top_per_category
        disp_all = hits[:limit] if limit > 0 else hits
        disp_new = all_new[:limit] if limit > 0 else all_new
        disp_existing = all_existing[:limit] if limit > 0 else all_existing

        entry: Dict = {
            "id": str(cat.get("id", "")),
            "file": str(cat.get("file", "")),
            "label": str(cat.get("label", "")),
            "matched": len(hits),
            "terms": disp_new if (args.new_only and has_knowledge_dir) else disp_all,
        }
        if has_knowledge_dir:
            entry["new_count"] = len(all_new)
            entry["existing_count"] = len(all_existing)
            entry["new_terms"] = disp_new
            entry["existing_terms"] = disp_existing
        cat_results.append(entry)

    payload = {
        "corpus_path": str(corpus_path),
        "seeds_path": str(seeds_path),
        "knowledge_dir": resolved_knowledge_dir,
        "knowledge_files": knowledge_file_count,
        "new_only": bool(args.new_only),
        "file_count": len(target_files),
        "total_chars": total_chars,
        "min_count": args.min_count,
        "top_per_category": args.top_per_category,
        "files": file_summaries,
        "categories": cat_results,
    }

    if args.json:
        out_str = json.dumps(payload, ensure_ascii=False, indent=2)
    else:
        lines = [
            "# Traditional Motif Scan Report",
            "",
            f"- Corpus: `{corpus_path}` ({len(target_files)} file(s), {total_chars} chars)",
        ]
        for fs in file_summaries:
            lines.append(f"  - {fs['name']} [{fs['encoding']}, {fs['chars']} chars]")
        if has_knowledge_dir:
            lines.append(
                f"- KnowledgeDir: `{resolved_knowledge_dir}` ({knowledge_file_count} topic file(s), NewOnly: {bool(args.new_only)})"
            )
        lines.append(f"- MinCount: {args.min_count} | TopPerCategory: {args.top_per_category}")
        lines.append("")
        for cr in cat_results:
            if has_knowledge_dir:
                lines.append(
                    f"## {cr['label']} (`{cr['file']}`, matched: {cr['matched']} | new: {cr['new_count']} | existing: {cr['existing_count']})"
                )
                if not cr["new_terms"]:
                    lines.append("- [NEW] (none)")
                else:
                    lines.append("- [NEW] " + ", ".join(f"{t['term']} ({t['count']})" for t in cr["new_terms"]))
                if (not args.new_only) and cr["existing_terms"]:
                    lines.append("- [EXISTS] " + ", ".join(f"{t['term']} ({t['count']})" for t in cr["existing_terms"]))
            else:
                lines.append(f"## {cr['label']} (`{cr['file']}`, matched: {cr['matched']})")
                if not cr["terms"]:
                    lines.append(f"- (no matches >= {args.min_count})")
                else:
                    lines.append("- " + ", ".join(f"{t['term']} ({t['count']})" for t in cr["terms"]))
            lines.append("")
        out_str = "\n".join(lines).rstrip()

    if args.output:
        write_utf8_no_bom(Path(args.output).resolve(), out_str + "\n")

    print(out_str)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
