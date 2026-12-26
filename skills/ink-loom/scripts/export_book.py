#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Merge markdown chapters under a book directory into .txt (default) or styled .pdf.

Zero third-party dependencies (Python 3.9+ standard library only).
Cross-platform (Windows / macOS / Linux):
  - Resolves book title from 01-macro/bible.md (preferred) or legacy 00-bible.md.
  - Recursively scans 03-micro/chapters/ (preferred) or legacy chapters/ in natural volume & chapter order.
  - Defaults to --format txt (utf8 / utf8bom / gb18030).
  - With --format pdf, renders HTML + CSS templates using headless Microsoft Edge / Google Chrome / Chromium.
"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import OrderedDict
from pathlib import Path
from typing import Dict, List, Optional

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

SCENE_BREAK_RE = re.compile(r"^([-*_]\s*){3,}$")
HEADING_RE = re.compile(r"^(#+)\s+(.+)$")
QUOTE_LINE_RE = re.compile(r"^\s*(?:>\s*)+(.+)$")
YAML_KV_RE = re.compile(r"^\s*([A-Za-z0-9_-]+)\s*:\s*(.+?)\s*$")
BOOK_TITLE_RE = re.compile(r"《([^》]+)》")
VOL_DIR_SIMPLE_RE = re.compile(r"^vol0*(\d+)$", re.IGNORECASE)
VOL_DIR_NAMED_RE = re.compile(r"^vol0*(\d+)[-_.\s]+(.+)$", re.IGNORECASE)


def read_utf8(file_path: Path) -> str:
    return file_path.read_text(encoding="utf-8-sig")


def write_utf8_no_bom(file_path: Path, content: str) -> None:
    file_path.parent.mkdir(parents=True, exist_ok=True)
    file_path.write_text(content, encoding="utf-8", newline="\n")


def strip_inline_markdown(line: str) -> str:
    s = re.sub(r"^\s*(?:>\s*)+", "", line)
    s = re.sub(r"~~(.+?)~~", r"\1", s)
    s = re.sub(r"\*\*(.+?)\*\*", r"\1", s)
    s = re.sub(r"\*(.+?)\*", r"\1", s)
    s = re.sub(r"__(.+?)__", r"\1", s)
    s = re.sub(r"(?<![A-Za-z0-9_])_(.+?)_(?![A-Za-z0-9_])", r"\1", s)
    return s.rstrip()


def inline_markdown_to_html(text: str) -> str:
    s = html.escape(text, quote=True)
    s = re.sub(r"~~(.+?)~~", r"<del>\1</del>", s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"__(.+?)__", r"<strong>\1</strong>", s)
    s = re.sub(r"\*(.+?)\*", r"<em>\1</em>", s)
    s = re.sub(r"(?<![A-Za-z0-9_])_(.+?)_(?![A-Za-z0-9_])", r"<em>\1</em>", s)
    return s


def read_template_metadata(template_dir: Path, fallback_name: str, source_label: str) -> Dict:
    meta: Dict = {
        "name": fallback_name,
        "display_name": fallback_name,
        "description": "",
        "page_size": "Custom",
        "recommended_for": "",
        "toc_title": "目录",
        "show_cover": True,
        "show_toc": True,
        "show_volume_headers": True,
        "page_break_per_chapter": True,
        "source": source_label,
        "dir": template_dir,
        "css_path": template_dir / "style.css",
    }
    json_path = template_dir / "template.json"
    if json_path.is_file():
        obj = json.loads(read_utf8(json_path))
        for key in (
            "name",
            "display_name",
            "description",
            "page_size",
            "recommended_for",
            "toc_title",
        ):
            if obj.get(key) is not None:
                meta[key] = str(obj[key])
        for key in ("show_cover", "show_toc", "show_volume_headers", "page_break_per_chapter"):
            if obj.get(key) is not None:
                meta[key] = bool(obj[key])
    return meta


def get_available_pdf_templates() -> "OrderedDict[str, Dict]":
    templates: "OrderedDict[str, Dict]" = OrderedDict()
    builtin_root = (Path(__file__).resolve().parent / ".." / "resources" / "pdf-templates").resolve()
    if builtin_root.is_dir():
        for d in sorted((p for p in builtin_root.iterdir() if p.is_dir()), key=lambda p: p.name.lower()):
            if (d / "style.css").is_file():
                templates[d.name] = read_template_metadata(d, d.name, "builtin")

    ws_root = Path("templates/pdf").resolve()
    if ws_root.is_dir():
        for d in sorted((p for p in ws_root.iterdir() if p.is_dir()), key=lambda p: p.name.lower()):
            if (d / "style.css").is_file():
                templates[d.name] = read_template_metadata(d, d.name, "workspace")

    return templates


def resolve_pdf_template(spec: str) -> Dict:
    avail = get_available_pdf_templates()
    if spec in avail:
        return avail[spec]

    candidate = Path(spec).resolve()
    if candidate.is_dir() and (candidate / "style.css").is_file():
        return read_template_metadata(candidate, candidate.name, "custom-dir")
    if candidate.is_file():
        meta = read_template_metadata(candidate.parent, candidate.stem, "custom-css")
        meta["css_path"] = candidate
        return meta

    valid = ", ".join(avail.keys())
    raise SystemExit(f"ERROR: PDF template not found: '{spec}'. Available templates: {valid}")


def find_headless_browser(explicit_path: str) -> str:
    if explicit_path:
        p = Path(explicit_path).resolve()
        if not p.is_file():
            raise SystemExit(f"ERROR: BrowserPath not found: {p}")
        return str(p)

    candidates: List[str] = []
    if sys.platform.startswith("win"):
        pf86 = os.environ.get("ProgramFiles(x86)", "")
        pf = os.environ.get("ProgramFiles", "")
        local_app = os.environ.get("LocalAppData", "")
        for base, rel in (
            (pf86, r"Microsoft\Edge\Application\msedge.exe"),
            (pf, r"Microsoft\Edge\Application\msedge.exe"),
            (pf, r"Google\Chrome\Application\chrome.exe"),
            (pf86, r"Google\Chrome\Application\chrome.exe"),
            (local_app, r"Google\Chrome\Application\chrome.exe"),
        ):
            if base:
                candidates.append(str(Path(base) / rel))
    elif sys.platform == "darwin":
        candidates.extend(
            [
                "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
                "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                "/Applications/Chromium.app/Contents/MacOS/Chromium",
            ]
        )

    for c in candidates:
        if Path(c).is_file():
            return c

    for cmd in ("msedge", "microsoft-edge", "google-chrome", "google-chrome-stable", "chrome", "chromium", "chromium-browser"):
        found = shutil.which(cmd)
        if found:
            return found

    raise SystemExit(
        "ERROR: No Chromium browser (Microsoft Edge / Google Chrome / Chromium) found for PDF export. "
        "Install one or pass --browser-path."
    )


def resolve_book_title(book_dir: Path, fallback_name: str) -> str:
    for rel in ("01-macro/bible.md", "00-bible.md"):
        bible_path = book_dir / rel
        if bible_path.is_file():
            lines = read_utf8(bible_path).replace("\r\n", "\n").replace("\r", "\n").split("\n")
            for ln in lines:
                t = ln.strip()
                m = HEADING_RE.match(t)
                if m:
                    heading = m.group(2).strip()
                    bm = BOOK_TITLE_RE.search(heading)
                    return bm.group(1).strip() if bm else heading
    return fallback_name


def resolve_or_save_author(explicit_author: str, config_path: str, require_author: bool) -> str:
    cfg_path = Path(config_path).resolve()
    resolved = ""

    if explicit_author and explicit_author.strip():
        resolved = explicit_author.strip()
        cfg_data: Dict = {}
        if cfg_path.is_file():
            try:
                raw = read_utf8(cfg_path)
                if raw.strip():
                    loaded = json.loads(raw)
                    if isinstance(loaded, dict):
                        cfg_data.update(loaded)
            except (json.JSONDecodeError, OSError):
                pass
        cfg_data["author"] = resolved
        write_utf8_no_bom(cfg_path, json.dumps(cfg_data, ensure_ascii=False, indent=2) + "\n")
        return resolved

    if cfg_path.is_file():
        raw = read_utf8(cfg_path)
        if raw.strip():
            loaded = json.loads(raw)
            if isinstance(loaded, dict):
                val = loaded.get("author")
                if val is not None and str(val).strip():
                    resolved = str(val).strip()

    if require_author and not resolved:
        print(
            f"ERROR: AUTHOR_REQUIRED: Author name is not configured in '{cfg_path}'. "
            f"Ask the user for their author name and re-run with --author '<name>' "
            f"(it will be saved automatically to '{cfg_path}').",
            file=sys.stderr,
        )
        sys.exit(2)

    return resolved


def chapter_sort_key(file_path: Path, chapters_root: Path) -> str:
    rel = file_path.relative_to(chapters_root)
    parts = list(rel.parts)
    if len(parts) <= 1:
        stem = file_path.stem
        return "0/" + re.sub(r"\d+", lambda m: m.group(0).zfill(8), stem).lower()
    norm_parts = []
    for i, seg in enumerate(parts):
        if i == len(parts) - 1:
            seg = Path(seg).stem
        norm_parts.append(re.sub(r"\d+", lambda m: m.group(0).zfill(8), seg).lower())
    return "1/" + "/".join(norm_parts)


def resolve_fallback_volume_name(file_path: Path, chapters_root: Path) -> str:
    rel = file_path.relative_to(chapters_root)
    if len(rel.parts) <= 1:
        return ""
    top_dir = rel.parts[0]
    m1 = VOL_DIR_SIMPLE_RE.match(top_dir)
    if m1:
        return f"第{m1.group(1)}卷"
    m2 = VOL_DIR_NAMED_RE.match(top_dir)
    if m2:
        return f"第{m2.group(1)}卷·{m2.group(2).strip()}"
    return top_dir


def strip_yaml_frontmatter(lines: List[str]) -> tuple[Dict[str, str], int]:
    meta: Dict[str, str] = {}
    if len(lines) > 1 and lines[0].strip() == "---":
        for k in range(1, len(lines)):
            if lines[k].strip() == "---":
                for m in range(1, k):
                    kv = YAML_KV_RE.match(lines[m])
                    if kv:
                        key = kv.group(1).lower()
                        val = kv.group(2).strip()
                        if len(val) >= 2 and ((val[0] == '"' and val[-1] == '"') or (val[0] == "'" and val[-1] == "'")):
                            val = val[1:-1]
                        meta[key] = val
                return meta, k + 1
    return meta, 0


def parse_chapter_for_pdf(file_path: Path, default_name: str, fallback_volume: str = "") -> Dict:
    lines = read_utf8(file_path).replace("\r\n", "\n").replace("\r", "\n").split("\n")
    meta, start_idx = strip_yaml_frontmatter(lines)

    chapter_title = ""
    body_parts: List[str] = []
    in_quote = False
    non_ws_chars = 0

    for raw_line in lines[start_idx:]:
        trimmed = raw_line.strip()
        if not trimmed:
            if in_quote:
                body_parts.append("</blockquote>")
                in_quote = False
            continue

        if SCENE_BREAK_RE.match(trimmed):
            if in_quote:
                body_parts.append("</blockquote>")
                in_quote = False
            body_parts.append('<div class="scene-break" aria-hidden="true"></div>')
            continue

        hm = HEADING_RE.match(trimmed)
        if hm:
            hashes, h_text = hm.group(1), hm.group(2).strip()
            if not chapter_title and len(hashes) <= 2:
                chapter_title = h_text
                non_ws_chars += len(re.sub(r"\s+", "", h_text))
                continue
            if in_quote:
                body_parts.append("</blockquote>")
                in_quote = False
            non_ws_chars += len(re.sub(r"\s+", "", strip_inline_markdown(h_text)))
            body_parts.append(f'<h2 class="section-heading">{inline_markdown_to_html(h_text)}</h2>')
            continue

        qm = QUOTE_LINE_RE.match(trimmed)
        if qm:
            q_text = qm.group(1).strip()
            if not in_quote:
                body_parts.append("<blockquote>")
                in_quote = True
            non_ws_chars += len(re.sub(r"\s+", "", strip_inline_markdown(q_text)))
            body_parts.append(f"<p>{inline_markdown_to_html(q_text)}</p>")
            continue

        if in_quote:
            body_parts.append("</blockquote>")
            in_quote = False

        non_ws_chars += len(re.sub(r"\s+", "", strip_inline_markdown(trimmed)))
        body_parts.append(f"<p>{inline_markdown_to_html(trimmed)}</p>")

    if in_quote:
        body_parts.append("</blockquote>")

    if not chapter_title:
        chapter_title = meta.get("title") or default_name

    volume_name = (meta.get("volume") or "").strip() or fallback_volume
    return {
        "title": chapter_title,
        "volume": volume_name,
        "volume_id": "",
        "body_html": "\n".join(body_parts),
        "chars": non_ws_chars,
    }


def export_txt(chapter_files: List[Path], output_path: Path, encoding_choice: str) -> int:
    chunks: List[str] = []
    total_non_ws = 0
    for cf in chapter_files:
        lines = read_utf8(cf).replace("\r\n", "\n").replace("\r", "\n").split("\n")
        _, start_idx = strip_yaml_frontmatter(lines)

        chapter_lines: List[str] = []
        for line in lines[start_idx:]:
            trimmed = line.strip()
            if SCENE_BREAK_RE.match(trimmed):
                chapter_lines.append("***")
                continue
            hm = HEADING_RE.match(trimmed)
            if hm:
                line = hm.group(2).strip()
            line = strip_inline_markdown(line)
            chapter_lines.append(line)

        chapter_text = "\r\n".join(chapter_lines).strip()
        total_non_ws += len(re.sub(r"\s+", "", chapter_text))
        chunks.append(chapter_text)

    merged = "\r\n\r\n\r\n".join(chunks).rstrip() + "\r\n"
    enc_map = {"utf8": "utf-8", "utf8bom": "utf-8-sig", "gb18030": "gb18030"}
    output_path.write_bytes(merged.encode(enc_map[encoding_choice], errors="replace"))
    return total_non_ws


def export_pdf(
    chapter_files: List[Path],
    chapters_root: Path,
    book_dir: Path,
    book_name: str,
    output_path: Path,
    args: argparse.Namespace,
) -> tuple[str, int]:
    tpl = resolve_pdf_template(args.pdf_template)
    show_cover = bool(tpl["show_cover"]) and not args.no_cover
    show_toc = bool(tpl["show_toc"]) and not args.no_toc
    show_volumes = bool(tpl["show_volume_headers"])
    page_break_chapters = bool(tpl["page_break_per_chapter"])

    resolved_author = resolve_or_save_author(args.author, args.author_config, show_cover)
    browser_exe = find_headless_browser(args.browser_path)
    book_title = resolve_book_title(book_dir, book_name)

    parsed_chapters: List[Dict] = []
    total_non_ws = 0
    for cf in chapter_files:
        fallback_vol = resolve_fallback_volume_name(cf, chapters_root)
        ch_data = parse_chapter_for_pdf(cf, cf.stem, fallback_vol)
        total_non_ws += ch_data["chars"]
        parsed_chapters.append(ch_data)

    vol_idx = 0
    prev_vol = ""
    for ch in parsed_chapters:
        if show_volumes and ch["volume"] and ch["volume"] != prev_vol:
            vol_idx += 1
            ch["volume_id"] = f"vol-{vol_idx}"
            prev_vol = ch["volume"]

    css_raw = read_utf8(tpl["css_path"])
    css_title = book_title.replace("\\", "\\\\").replace('"', '\\"').replace("\r", " ").replace("\n", " ")
    css_content = css_raw.replace("{{BOOK_TITLE}}", css_title)

    body_class = "page-break-chapters" if page_break_chapters else ""
    parts: List[str] = [
        "<!DOCTYPE html>",
        '<html lang="zh-CN">',
        "<head>",
        '<meta charset="utf-8">',
        f"<title>{html.escape(book_title)}</title>",
        "<style>",
        css_content,
        "</style>",
        "</head>",
        f'<body class="{body_class}">',
    ]

    if show_cover:
        parts.extend(
            [
                '<section class="cover-page">',
                '  <div class="cover-inner">',
                f'    <h1 class="cover-title">{html.escape(book_title)}</h1>',
                f'    <p class="cover-author">{html.escape(resolved_author)}</p>',
                "  </div>",
                "</section>",
            ]
        )

    if show_toc:
        parts.extend(
            [
                '<nav class="toc-page">',
                f'  <h2 class="toc-heading">{html.escape(tpl["toc_title"])}</h2>',
                '  <ol class="toc-list">',
            ]
        )
        for idx, ch in enumerate(parsed_chapters, start=1):
            ch_id = f"ch-{idx}"
            if show_volumes and ch["volume_id"]:
                parts.append(f'    <li class="toc-volume"><a href="#{ch["volume_id"]}">{html.escape(ch["volume"])}</a></li>')
            parts.append(f'    <li class="toc-item"><a href="#{ch_id}">{html.escape(ch["title"])}</a></li>')
        parts.extend(["  </ol>", "</nav>"])

    for idx, ch in enumerate(parsed_chapters):
        ch_id = f"ch-{idx + 1}"
        has_vol_divider = show_volumes and bool(ch["volume_id"])
        if has_vol_divider:
            vol_style = ' style="page-break-before: auto; break-before: auto;"' if (not show_cover and not show_toc and idx == 0) else ""
            parts.extend(
                [
                    f'<section class="volume-page" id="{ch["volume_id"]}"{vol_style}>',
                    '  <div class="volume-inner">',
                    f'    <h1 class="volume-title">{html.escape(ch["volume"])}</h1>',
                    "  </div>",
                    "</section>",
                ]
            )
        ch_classes = ["chapter"]
        if idx == 0:
            ch_classes.append("first-chapter")
        if has_vol_divider:
            ch_classes.append("after-volume")
        parts.extend(
            [
                f'<article class="{" ".join(ch_classes)}" id="{ch_id}">',
                f'  <h1 class="chapter-title">{html.escape(ch["title"])}</h1>',
                '  <div class="chapter-body">',
                ch["body_html"],
                "  </div>",
                "</article>",
            ]
        )

    parts.extend(["</body>", "</html>"])
    html_final = "\n".join(parts)

    if args.keep_html:
        write_utf8_no_bom(output_path.with_suffix(".html"), html_final)

    with tempfile.TemporaryDirectory(prefix="ink-loom-pdf-") as tmp_dir:
        tmp = Path(tmp_dir)
        tmp_html = tmp / "book.html"
        tmp_pdf = tmp / "book.pdf"
        tmp_profile = tmp / "browser-profile"
        tmp_profile.mkdir(parents=True, exist_ok=True)
        write_utf8_no_bom(tmp_html, html_final)

        cmd = [
            browser_exe,
            "--headless=new",
            "--disable-gpu",
            "--no-first-run",
            "--no-default-browser-check",
            "--disable-extensions",
            "--disable-crash-reporter",
            "--allow-file-access-from-files",
            f"--user-data-dir={tmp_profile}",
            "--no-pdf-header-footer",
            f"--print-to-pdf={tmp_pdf}",
            tmp_html.as_uri(),
        ]
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60, encoding="utf-8", errors="replace")
        except subprocess.TimeoutExpired as exc:
            raise SystemExit(
                "ERROR: Headless browser PDF rendering timed out after 60s. "
                "Note: sandboxed terminals may block Chromium headless; retry outside sandbox."
            ) from exc

        if not tmp_pdf.is_file():
            err_msg = (proc.stderr or proc.stdout or "").strip()
            raise SystemExit(f"ERROR: PDF generation failed (exit code {proc.returncode}). {err_msg}")

        pdf_bytes = tmp_pdf.read_bytes()
        if not pdf_bytes.startswith(b"%PDF-"):
            raise SystemExit("ERROR: Generated file is not a valid PDF.")

        shutil.copyfile(tmp_pdf, output_path)

    return tpl["name"], total_non_ws


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Merge markdown chapters under a book directory into .txt (default) or styled .pdf."
    )
    parser.add_argument("--book-dir", default="", help="Path to books/<book-name>")
    parser.add_argument("--output", default="", help="Optional output file path")
    parser.add_argument("--format", choices=["txt", "pdf"], default="txt", help="Export format (default: txt)")
    parser.add_argument("--encoding", choices=["utf8", "utf8bom", "gb18030"], default="utf8", help="TXT encoding (default: utf8)")
    parser.add_argument("--pdf-template", default="classic-book", help="PDF template name or path (default: classic-book)")
    parser.add_argument("--author", default="", help="Author name (saved to --author-config when provided)")
    parser.add_argument("--author-config", default="ink-loom.local.json", help="Local author config JSON (default: ink-loom.local.json)")
    parser.add_argument("--browser-path", default="", help="Optional explicit Edge/Chrome/Chromium executable path")
    parser.add_argument("--no-cover", action="store_true", help="Omit PDF cover page")
    parser.add_argument("--no-toc", action="store_true", help="Omit PDF table of contents")
    parser.add_argument("--keep-html", action="store_true", help="Keep intermediate HTML alongside PDF")
    parser.add_argument("--list-templates", action="store_true", help="List available PDF templates and exit")
    args = parser.parse_args(argv)

    if args.list_templates:
        avail = get_available_pdf_templates()
        print("=== Available PDF Templates ===")
        for t in avail.values():
            print(f"- {t['name']} [{t['source']}] | {t['page_size']} | {t['display_name']}")
            if t["description"]:
                print(f"  {t['description']}")
            if t["recommended_for"]:
                print(f"  Recommended: {t['recommended_for']}")
        return 0

    if not args.book_dir:
        print("ERROR: --book-dir is required unless --list-templates is specified.", file=sys.stderr)
        return 1

    book_dir = Path(args.book_dir).resolve()
    if not book_dir.exists():
        print(f"ERROR: BookDir not found: {book_dir}", file=sys.stderr)
        return 1

    micro_chapters = book_dir / "03-micro" / "chapters"
    legacy_chapters = book_dir / "chapters"
    if micro_chapters.is_dir():
        chapters_dir = micro_chapters
    elif legacy_chapters.is_dir():
        chapters_dir = legacy_chapters
    else:
        print(f"ERROR: chapters directory not found inside: {book_dir} (checked 03-micro/chapters and chapters)", file=sys.stderr)
        return 1

    book_name = book_dir.name
    default_ext = ".pdf" if args.format == "pdf" else ".txt"
    if args.output:
        output_path = Path(args.output).resolve()
        output_path.parent.mkdir(parents=True, exist_ok=True)
    else:
        export_dir = book_dir / "export"
        export_dir.mkdir(parents=True, exist_ok=True)
        output_path = export_dir / f"{book_name}{default_ext}"

    chapter_files = sorted(
        (p for p in chapters_dir.rglob("*") if p.is_file() and p.suffix.lower() == ".md" and p.name.lower() != "readme.md"),
        key=lambda p: chapter_sort_key(p, chapters_dir),
    )
    if not chapter_files:
        print(f"ERROR: No .md chapters found in: {chapters_dir}", file=sys.stderr)
        return 1

    if args.format == "txt":
        total_non_ws = export_txt(chapter_files, output_path, args.encoding)
        print(
            f"Exported: {output_path} | Format: txt | Chapters: {len(chapter_files)} "
            f"| Non-WS Chars: {total_non_ws} | Encoding: {args.encoding}"
        )
        return 0

    tpl_name, total_non_ws = export_pdf(chapter_files, chapters_dir, book_dir, book_name, output_path, args)
    print(
        f"Exported: {output_path} | Format: pdf | Template: {tpl_name} "
        f"| Chapters: {len(chapter_files)} | Non-WS Chars: {total_non_ws}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
