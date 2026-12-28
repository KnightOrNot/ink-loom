#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build a zero-spoiler reading pack and persona prompts for blind reader testing.

Zero third-party dependencies (Python 3.9+ standard library only).
Cross-platform (Windows / macOS / Linux):
  - Resolves chapter files from 03-micro/chapters/ (preferred) or legacy chapters/,
    or accepts explicit --files paths.
  - Physically strips YAML frontmatter (volume / pov / status metadata) and HTML
    comments (<!-- ... -->) so blind reader subagents never see author notes.
  - Emits ready-to-use read-only subagent prompts for selected reader personas:
    pacing (连载追更党), logic (逻辑考据党), craft (人物与质感党).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)
CHAPTER_NUM_RE = re.compile(r"(?:ch|chapter|第)?0*(\d+)", re.IGNORECASE)

PERSONA_DEFS: Dict[str, Dict[str, str]] = {
    "pacing": {
        "label": "连载追更党（节奏与钩子敏感型）",
        "focus": (
            "你最在意前 500 字抓不抓人、哪一段开始走神想跳读、铺垫过久有没有给回馈、"
            "情绪/悬念是否兑现，以及章末钩子到底逼不逼人点下一章。"
        ),
    },
    "logic": {
        "label": "逻辑考据党（信息清晰度与动机敏感型）",
        "focus": (
            "你最在意哪些专有名词/规矩/关系凭空冒出来没给够上下文、"
            "哪处人物突然转弯或合作觉得“缺了一步动机”、因果链与反转支撑度够不够。"
        ),
    },
    "craft": {
        "label": "人物与质感党（文气与立体度敏感型）",
        "focus": (
            "你最在意遮掉身份头衔谁立住了、谁像工具人/撞脸、哪段对话像人话哪段像背设定、"
            "哪些器物或留白节奏最打动人（提醒作者别误删）。"
        ),
    },
}


def read_utf8(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig")


def write_utf8(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def strip_frontmatter_and_comments(raw: str) -> str:
    text = raw.replace("\r\n", "\n").replace("\r", "\n")
    lines = text.split("\n")
    start_idx = 0
    if len(lines) > 1 and lines[0].strip() == "---":
        for k in range(1, len(lines)):
            if lines[k].strip() == "---":
                start_idx = k + 1
                break
    body = "\n".join(lines[start_idx:])
    body = HTML_COMMENT_RE.sub("", body)
    # Collapse excessive leading blank lines left by stripping metadata
    body = re.sub(r"^\n+", "", body)
    return body.rstrip() + "\n"


def chapter_sort_key(path: Path, root: Optional[Path] = None) -> Tuple[int, str]:
    num = extract_chapter_number(path)
    sort_num = num if num is not None else 10**9
    rel = str(path.relative_to(root)) if root and path.is_relative_to(root) else path.name
    norm_rel = re.sub(r"\d+", lambda m: m.group(0).zfill(8), rel).lower()
    return (sort_num, norm_rel)


def extract_chapter_number(path: Path) -> Optional[int]:
    m = CHAPTER_NUM_RE.search(path.stem)
    if not m:
        return None
    return int(m.group(1))


def parse_chapter_spec(spec: str) -> Set[int]:
    nums: Set[int] = set()
    for part in re.split(r"[,，\s]+", spec.strip()):
        if not part:
            continue
        rm = re.fullmatch(r"(\d+)\s*[-~～到]\s*(\d+)", part)
        if rm:
            a, b = int(rm.group(1)), int(rm.group(2))
            if a > b:
                a, b = b, a
            nums.update(range(a, b + 1))
        elif part.isdigit():
            nums.add(int(part))
        else:
            raise SystemExit(f"ERROR: Invalid --chapters token: '{part}' (expected e.g. '1-3' or '1,2,3')")
    return nums


def parse_personas(spec: str) -> List[str]:
    raw = spec.strip().lower()
    if raw == "all":
        return list(PERSONA_DEFS.keys())
    selected: List[str] = []
    for part in re.split(r"[,，\s]+", raw):
        if not part:
            continue
        if part not in PERSONA_DEFS:
            valid = ", ".join(list(PERSONA_DEFS.keys()) + ["all"])
            raise SystemExit(f"ERROR: Unknown persona '{part}'. Valid options: {valid}")
        if part not in selected:
            selected.append(part)
    if not selected:
        raise SystemExit("ERROR: --personas must select at least one persona")
    return selected


def find_chapters_root(book_dir: Path) -> Path:
    for rel in ("03-micro/chapters", "chapters"):
        cand = book_dir / rel
        if cand.is_dir():
            return cand
    raise SystemExit(f"ERROR: No chapters directory found under {book_dir} (checked 03-micro/chapters and chapters)")


def resolve_chapters_from_book(book_dir: Path, chapters_spec: str) -> List[Tuple[Optional[int], Path]]:
    root = find_chapters_root(book_dir)
    all_files = [
        p
        for p in root.rglob("*")
        if p.is_file()
        and p.suffix.lower() in (".md", ".txt")
        and p.name.lower() != "readme.md"
    ]
    all_files.sort(key=lambda p: chapter_sort_key(p, root))
    if not all_files:
        raise SystemExit(f"ERROR: No chapter files found under {root}")

    if not chapters_spec.strip():
        return [(extract_chapter_number(p), p) for p in all_files[:3]]

    wanted = parse_chapter_spec(chapters_spec)
    matched: List[Tuple[Optional[int], Path]] = []
    for p in all_files:
        num = extract_chapter_number(p)
        if num is not None and num in wanted:
            matched.append((num, p))
    if not matched:
        raise SystemExit(f"ERROR: No chapters matching '{chapters_spec}' under {root}")
    return matched


def build_persona_prompt(persona_key: str, pack_path: Optional[Path], has_bridge: bool) -> str:
    p = PERSONA_DEFS[persona_key]
    if pack_path is not None:
        source_line = (
            f"请只读取以下已剥离全部设定与作者注释的纯正文打包文件：\n"
            f"- {pack_path.resolve()}\n"
            f"严禁检索或读取其他任何目录文件（尤其是任何书籍工程下的 01-macro/、02-meso/ 与设定文档）。"
        )
    else:
        source_line = (
            "请只阅读我随本消息贴给你的纯正文内容（严禁检索或读取任何设定、大纲或笔记文件）。"
        )
    bridge_note = (
        "（文首附有极简公开前情桥接，仅作此前已公开信息参考。）\n"
        if has_bridge
        else ""
    )
    return (
        f"你是一位刚点开这本中文连载小说的普通读者，你完全不知道作者的大纲、设定或后续结局，也不要用写作教程术语评判。\n"
        f"本次请只扮演读者画像：【{p['label']}】——{p['focus']}\n\n"
        f"{source_line}\n"
        f"{bridge_note}\n"
        "请不带客套夸奖地输出《盲测读者体验报告》（禁用“写得很好/节奏紧凑/人物鲜明”等空泛套话）：\n"
        "1. 跳读/走神热区（1–3 处）：章/行号或原句 | 为什么走神\n"
        "2. 信息雾与作者诅咒（1–3 处）：章/行号或原句 | 哪里没看懂或觉得动机缺桥\n"
        "3. 真实追更动力检验：读完脑中最想追问的 Top 2–3 个问题 + 章末钩子评级（强迫点下章 / 有兴趣继续 / 无感可放下）+ 理由\n"
        "4. 人物印象快照：仅凭正文，各用 1 句大白话复述每个主要出场角色给你的印象（记住谁、觉得谁像纸片/撞脸）\n"
        "5. 不可改坏的高光瞬间（1–2 处）：具体原句或画面 + 为什么打动你\n\n"
        "铁律：每条必须引原文举证；若某处你觉得像是故意留的悬念但让你摸不着头脑，也请如实标出困惑，由作者自行判断留删。"
    )


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build a zero-spoiler blind-reader pack (strips YAML frontmatter & HTML comments) and persona prompts."
    )
    parser.add_argument("--book-dir", default="", help="Book root directory (checks 03-micro/chapters then chapters/)")
    parser.add_argument("--chapters", default="", help="Chapter range or list, e.g. '1-3' or '1,2,3' (default: first 3)")
    parser.add_argument("--files", nargs="+", default=[], help="Explicit chapter file paths (overrides --book-dir/--chapters)")
    parser.add_argument("--personas", default="pacing,craft", help="Comma-separated personas: pacing, logic, craft, or all")
    parser.add_argument("--bridge", default="", help="Optional brief public bridge text (<=5 sentences; avoid for ch 1-3)")
    parser.add_argument("--output", default="", help="Optional output path for the stripped blind reading pack (.md)")
    parser.add_argument("--json", action="store_true", help="Output structured JSON")
    args = parser.parse_args(argv)

    personas = parse_personas(args.personas)
    warnings: List[str] = []

    if args.files:
        resolved: List[Tuple[Optional[int], Path]] = []
        for f in args.files:
            fp = Path(f).resolve()
            if not fp.is_file():
                raise SystemExit(f"ERROR: Chapter file not found: {fp}")
            resolved.append((extract_chapter_number(fp), fp))
    elif args.book_dir:
        bd = Path(args.book_dir).resolve()
        if not bd.is_dir():
            raise SystemExit(f"ERROR: Book directory not found: {bd}")
        resolved = resolve_chapters_from_book(bd, args.chapters)
    else:
        raise SystemExit("ERROR: Provide either --book-dir or --files")

    if len(resolved) > 5:
        warnings.append(
            f"Selected {len(resolved)} chapters (>5 recommended max); long blind packs may dilute first-impression feedback."
        )

    first_num = resolved[0][0]
    bridge_text = args.bridge.strip()
    if bridge_text and first_num == 1:
        warnings.append(
            "Opening chapter 1 is included with --bridge text; consider omitting --bridge for pure cold-start blind testing."
        )

    chapter_meta: List[Dict] = []
    pack_blocks: List[str] = []
    if bridge_text:
        pack_blocks.append(f"【公开前情桥接】\n{bridge_text}\n")

    total_chars = 0
    opening_500 = ""
    for idx, (num, fp) in enumerate(resolved):
        cleaned = strip_frontmatter_and_comments(read_utf8(fp))
        non_ws = re.sub(r"\s+", "", cleaned)
        char_count = len(non_ws)
        total_chars += char_count
        if idx == 0:
            # Strip markdown heading hashes for the opening 500-char grab preview
            plain = re.sub(r"(?m)^#+\s*", "", cleaned).strip()
            plain_no_nl = re.sub(r"\n+", "\n", plain)
            opening_500 = plain_no_nl[:500]
        chapter_meta.append(
            {
                "chapter_num": num,
                "file": str(fp),
                "filename": fp.name,
                "non_ws_chars": char_count,
            }
        )
        pack_blocks.append(cleaned.rstrip())

    reading_text = ("\n\n---\n\n".join(pack_blocks)).rstrip() + "\n"

    pack_path: Optional[Path] = None
    if args.output:
        pack_path = Path(args.output).resolve()
        write_utf8(pack_path, reading_text)

    prompts = {
        k: {
            "label": PERSONA_DEFS[k]["label"],
            "prompt": build_persona_prompt(k, pack_path, bool(bridge_text)),
        }
        for k in personas
    }

    result = {
        "chapters": chapter_meta,
        "chapter_count": len(chapter_meta),
        "total_chars": total_chars,
        "opening_500_chars": opening_500,
        "bridge_included": bool(bridge_text),
        "pack_path": str(pack_path) if pack_path else "",
        "warnings": warnings,
        "subagent_prompts": prompts,
        "reading_text": reading_text if not pack_path else "",
    }

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    print("=== Blind Reader Pack Ready ===")
    ch_labels = ", ".join(c["filename"] for c in chapter_meta)
    print(f"Chapters ({len(chapter_meta)}): {ch_labels} | TotalChars: {total_chars}")
    if pack_path:
        print(f"PackFile: {pack_path} (YAML frontmatter & HTML comments stripped)")
    else:
        print("PackFile: (not saved; pass --output <path> to write a standalone file for subagents)")
    for w in warnings:
        print(f"[WARN] {w}")
    print("\n--- Ready-to-use Subagent Prompts ---")
    for k, info in prompts.items():
        print(f"\n[{k}] {info['label']}\n{info['prompt']}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
