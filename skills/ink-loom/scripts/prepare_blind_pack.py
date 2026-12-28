#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build a zero-spoiler reading pack, resident-reader memory bundle, and prompts.

Zero third-party dependencies (Python 3.9+ standard library only).
Cross-platform (Windows / macOS / Linux):
  - Resolves chapter files from 03-micro/chapters/ (preferred) or legacy chapters/,
    or accepts explicit --files paths.
  - Physically strips YAML frontmatter (volume / pov / status metadata) and HTML
    comments (<!-- ... -->) so blind reader subagents never see author notes.
  - Auto-discovers persistent transactional reader memories under
    <book-dir>/reader/{pacing,logic,craft}.md (or --reader-dir), automatically
    filtering out staged entries ### [chK] with K >= first selected chapter so
    re-reviews never leak dirty drafts of the current/later chapters.
  - Supports:
      * --mode combined (default for regular chapters): 1 subagent running all
        selected personas sequentially with isolated memory blocks (low token).
      * --mode parallel (recommended for opening/climax/finale): separate prompts.
      * --prune-staged-from N: deterministically delete staged entries ### [chK]
        (K >= N) across reader/{pacing,logic,craft}.md while keeping Section 1
        (permanent forgetting-curve memory) untouched.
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
STAGED_HEADING_RE = re.compile(r"^###\s*\[?\s*ch0*(\d+)\s*\]?", re.IGNORECASE)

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


def split_reader_memory_sections(raw_text: str) -> Tuple[str, List[Tuple[Optional[int], str]]]:
    """Split a reader memory markdown into (permanent_and_header, [(ch_num, block_text), ...])."""
    text = raw_text.replace("\r\n", "\n").replace("\r", "\n")
    marker_match = re.search(r"(?m)^##\s+二、.*$", text)
    if not marker_match:
        return text.rstrip(), []

    perm_part = text[: marker_match.end()].rstrip()
    staged_body = text[marker_match.end() :]
    lines = staged_body.split("\n")

    entries: List[Tuple[Optional[int], str]] = []
    preamble_lines: List[str] = []
    curr_num: Optional[int] = None
    curr_lines: List[str] = []
    in_entry = False

    for line in lines:
        hm = STAGED_HEADING_RE.match(line.strip())
        if hm:
            if in_entry:
                entries.append((curr_num, "\n".join(curr_lines).rstrip()))
            in_entry = True
            curr_num = int(hm.group(1))
            curr_lines = [line]
        elif in_entry:
            curr_lines.append(line)
        else:
            preamble_lines.append(line)

    if in_entry:
        entries.append((curr_num, "\n".join(curr_lines).rstrip()))

    preamble = "\n".join(preamble_lines).strip()
    if preamble:
        perm_part = perm_part + "\n\n" + preamble
    return perm_part, entries


def format_staged_range(ch_nums: List[int]) -> str:
    if not ch_nums:
        return "`无`"
    nums = sorted(set(ch_nums))
    if len(nums) == 1:
        return f"`ch{nums[0]:03d}`"
    return f"`ch{nums[0]:03d}–ch{nums[-1]:03d}`"


def prune_staged_in_dir(reader_dir: Path, from_chapter: int) -> Dict:
    """Remove all staged entries ### [chK] where K >= from_chapter, keeping Section 1 untouched."""
    if not reader_dir.is_dir():
        raise SystemExit(f"ERROR: Reader directory not found: {reader_dir}")
    report: Dict[str, Dict] = {}
    for key in PERSONA_DEFS:
        fp = reader_dir / f"{key}.md"
        if not fp.is_file():
            continue
        raw = read_utf8(fp)
        perm_and_hdr, entries = split_reader_memory_sections(raw)
        kept: List[Tuple[Optional[int], str]] = []
        removed: List[int] = []
        for cnum, blk in entries:
            if cnum is not None and cnum >= from_chapter:
                removed.append(cnum)
            else:
                kept.append((cnum, blk))
        kept_nums = [c for c, _ in kept if c is not None]
        new_range = format_staged_range(kept_nums)
        updated_hdr = re.sub(
            r"(?m)^(-\s*\*\*暂存覆盖范围\*\*[：:]\s*).*$",
            rf"\1{new_range}",
            perm_and_hdr,
        )
        blocks = [updated_hdr.rstrip()]
        if kept:
            blocks.append("\n\n".join(blk for _, blk in kept))
        new_text = "\n\n".join(blocks).rstrip() + "\n"
        write_utf8(fp, new_text)
        report[key] = {
            "file": str(fp),
            "removed_chapters": sorted(removed),
            "remaining_staged_chapters": sorted(kept_nums),
        }
    return report


def load_filtered_reader_memory(reader_dir: Optional[Path], persona_key: str, cutoff_ch: Optional[int]) -> Tuple[str, str]:
    """Return (memory_text_without_comments_and_future_staged, memory_file_path_or_empty)."""
    if reader_dir is None or not reader_dir.is_dir():
        return "", ""
    fp = reader_dir / f"{persona_key}.md"
    if not fp.is_file():
        return "", ""
    raw = read_utf8(fp)
    perm_and_hdr, entries = split_reader_memory_sections(raw)
    perm_clean = HTML_COMMENT_RE.sub("", perm_and_hdr).strip()
    # Keep only staged entries strictly BEFORE cutoff_ch so revising chapter N never sees old draft N
    prior_entries: List[str] = []
    for cnum, blk in entries:
        if cutoff_ch is None or (cnum is not None and cnum < cutoff_ch):
            prior_entries.append(HTML_COMMENT_RE.sub("", blk).strip())
    parts = [perm_clean]
    if prior_entries:
        parts.append("\n\n".join(prior_entries))
    return "\n\n".join(p for p in parts if p).strip(), str(fp)


def _source_instruction(pack_path: Optional[Path], has_bridge: bool, has_glossary: bool) -> str:
    if pack_path is not None:
        src = (
            f"请只读取以下已剥离全部设定与作者注释的纯正文打包文件：\n"
            f"- {pack_path.resolve()}\n"
            f"严禁检索或读取其他任何目录文件（尤其是任何书籍工程下的 01-macro/、02-meso/ 与设定文档）。"
        )
    else:
        src = "请只阅读我随本消息贴给你的纯正文内容（严禁检索或读取任何设定、大纲或笔记文件）。"
    notes: List[str] = []
    if has_bridge:
        notes.append("文首附有极简公开前情桥接，仅作此前已公开信息参考。")
    if has_glossary:
        notes.append("文首附有已登场公开专名/物件速查，勿将其误报为“突然跳出”。")
    if notes:
        src += "\n（" + " ".join(notes) + "）"
    return src


def build_single_persona_prompt(
    persona_key: str,
    pack_path: Optional[Path],
    memory_text: str,
    has_bridge: bool,
    has_glossary: bool,
) -> str:
    p = PERSONA_DEFS[persona_key]
    mem_block = (
        f"\n【你此前已读章节的常驻阅读记忆（只含本轮之前的已发布/已暂存内容）】\n{memory_text}\n"
        if memory_text
        else "\n【阅读记忆】本次为冷启动初读（无先前记忆）。\n"
    )
    return (
        f"你是一位持续追更这本中文连载小说的普通读者，你完全不知道作者的大纲、设定或后续结局，也不要用写作教程术语评判。\n"
        f"本次请只扮演读者画像：【{p['label']}】——{p['focus']}\n\n"
        f"{_source_instruction(pack_path, has_bridge, has_glossary)}\n"
        f"{mem_block}\n"
        "请不带客套夸奖地输出《盲测读者体验报告》（禁用“写得很好/节奏紧凑/人物鲜明”等空泛套话）：\n"
        "1. 跳读/走神热区（1–3 处）：章/行号或原句 | 为什么走神\n"
        "2. 信息雾与作者诅咒（1–3 处）：章/行号或原句 | 哪里没看懂、跟前文记忆哪处打架或觉得动机缺桥\n"
        "3. 真实追更动力检验：读完脑中最想追问的 Top 2–3 个问题 + 章末钩子评级（强迫点下章 / 有兴趣继续 / 无感可放下）+ 理由\n"
        "4. 人物印象快照：仅凭记忆与本章正文，各用 1 句大白话复述每个主要出场角色给你的印象（记住谁、觉得谁像纸片/撞脸）\n"
        "5. 不可改坏的高光瞬间（1–2 处）：具体原句或画面 + 为什么打动你\n"
        "6. 本章阅读记忆增量（严格站在普通读者视角，禁用任何作者全知剧透；仅当本轮定稿提交或暂存时落盘）：\n"
        "   - 关键记忆（1–2 句）：\n"
        "   - 人物印象变化（若有）：\n"
        "   - 新增/已解悬念（若有）：\n"
        "   - 遗忘曲线衰减建议（若有旧琐事可淡化/压缩至中景或远景残影）：\n\n"
        "铁律：每条必须引原文举证；若某处像是故意留的悬念但让你摸不着头脑，也请如实标出困惑，由作者自行判断留删。"
    )


def build_combined_prompt(
    personas: List[str],
    pack_path: Optional[Path],
    memory_map: Dict[str, str],
    has_bridge: bool,
    has_glossary: bool,
) -> str:
    persona_lines = "\n".join(
        f"- 【{PERSONA_DEFS[k]['label']}】：{PERSONA_DEFS[k]['focus']}" for k in personas
    )
    mem_sections: List[str] = []
    for k in personas:
        mt = memory_map.get(k, "")
        if mt:
            mem_sections.append(f"#### {PERSONA_DEFS[k]['label']} · 此前阅读记忆\n{mt}")
    mem_block = (
        "\n【各画像此前已读记忆（只含本轮之前的已发布/已暂存内容）】\n" + "\n\n".join(mem_sections) + "\n"
        if mem_sections
        else "\n【阅读记忆】本次为冷启动初读（无先前记忆）。\n"
    )
    return (
        "你是一位持续追更这本中文连载小说的普通读者，你完全不知道作者的大纲、设定或后续结局，也不要用写作教程术语评判。\n"
        "为节省开销，请在同一次阅读中**依次切换并独立输出**以下几位读者画像的精简《盲测读者体验报告》：\n"
        f"{persona_lines}\n\n"
        f"{_source_instruction(pack_path, has_bridge, has_glossary)}\n"
        f"{mem_block}\n"
        "每个画像都必须不带客套夸奖地按 6 栏输出（禁用空泛套话，每条引原文举证）：\n"
        "1. 跳读/走神热区（1–3 处）\n"
        "2. 信息雾与作者诅咒（1–3 处；若与前文记忆冲突请点明）\n"
        "3. 真实追更动力检验（Top 2–3 问题 + 章末钩子评级：强迫点下章 / 有兴趣继续 / 无感可放下 + 理由）\n"
        "4. 人物印象快照（各 1 句大白话，点出记忆点与撞脸风险）\n"
        "5. 不可改坏的高光瞬间（1–2 处）\n"
        "6. 本章阅读记忆增量（供暂存/发布提交，纯读者视角零剧透）：关键记忆 / 人物变化 / 新增或已解悬念 / 遗忘曲线衰减建议\n\n"
        "铁律：严禁画像之间互相迁就（比如追更党嫌拖的地方，质感党完全可以明确力保“千万别删”）。"
    )


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build a zero-spoiler blind-reader pack with resident reader memory and transactional staging."
    )
    parser.add_argument("--book-dir", default="", help="Book root directory (checks 03-micro/chapters, chapters, and reader/)")
    parser.add_argument("--chapters", default="", help="Chapter range or list, e.g. '1-3' or '5' (default: first 3)")
    parser.add_argument("--files", nargs="+", default=[], help="Explicit chapter file paths (overrides --book-dir/--chapters)")
    parser.add_argument("--personas", default="all", help="Comma-separated personas: pacing, logic, craft, or all (default: all)")
    parser.add_argument("--mode", choices=("combined", "parallel"), default="combined", help="combined (1 subagent, default) or parallel (1 per persona)")
    parser.add_argument("--reader-dir", default="", help="Optional reader memory directory (defaults to <book-dir>/reader)")
    parser.add_argument("--no-reader-memory", action="store_true", help="Ignore persistent reader memory (pure cold-start)")
    parser.add_argument("--prune-staged-from", type=int, default=None, help="Delete staged memory entries ### [chK] (K >= N) and exit")
    parser.add_argument("--bridge", default="", help="Optional brief public bridge text (<=5 sentences; avoid for ch 1-3)")
    parser.add_argument("--glossary", default="", help="Optional brief public entity/item glossary (<=5 items) to reduce cold-cut false positives")
    parser.add_argument("--output", default="", help="Optional output path for the stripped blind reading pack (.md)")
    parser.add_argument("--json", action="store_true", help="Output structured JSON")
    args = parser.parse_args(argv)

    # Resolve reader directory
    book_dir_path: Optional[Path] = Path(args.book_dir).resolve() if args.book_dir else None
    if book_dir_path is not None and not book_dir_path.is_dir():
        raise SystemExit(f"ERROR: Book directory not found: {book_dir_path}")

    reader_dir: Optional[Path] = None
    if args.reader_dir:
        reader_dir = Path(args.reader_dir).resolve()
    elif book_dir_path is not None:
        cand = book_dir_path / "reader"
        if cand.is_dir():
            reader_dir = cand

    # Maintenance mode: prune staged memory entries from chapter N onward
    if args.prune_staged_from is not None:
        if reader_dir is None:
            raise SystemExit("ERROR: --prune-staged-from requires --reader-dir or --book-dir containing reader/")
        prune_report = prune_staged_in_dir(reader_dir, args.prune_staged_from)
        if args.json:
            print(json.dumps({"pruned_from": args.prune_staged_from, "reader_dir": str(reader_dir), "files": prune_report}, ensure_ascii=False, indent=2))
        else:
            print(f"=== Pruned Staged Reader Memory (from ch{args.prune_staged_from:03d}) ===")
            for k, info in prune_report.items():
                print(f"  - [{k}] removed={info['removed_chapters']} remaining={info['remaining_staged_chapters']}")
        return 0

    personas = parse_personas(args.personas)
    warnings: List[str] = []

    if args.files:
        resolved: List[Tuple[Optional[int], Path]] = []
        for f in args.files:
            fp = Path(f).resolve()
            if not fp.is_file():
                raise SystemExit(f"ERROR: Chapter file not found: {fp}")
            resolved.append((extract_chapter_number(fp), fp))
    elif book_dir_path is not None:
        resolved = resolve_chapters_from_book(book_dir_path, args.chapters)
    else:
        raise SystemExit("ERROR: Provide either --book-dir or --files")

    if len(resolved) > 5:
        warnings.append(
            f"Selected {len(resolved)} chapters (>5 recommended max); long blind packs may dilute first-impression feedback."
        )

    ch_nums = [n for n, _ in resolved if n is not None]
    min_ch = min(ch_nums) if ch_nums else None
    first_num = resolved[0][0]
    bridge_text = args.bridge.strip()
    glossary_text = args.glossary.strip()
    if bridge_text and first_num == 1:
        warnings.append(
            "Opening chapter 1 is included with --bridge text; consider omitting --bridge for pure cold-start blind testing."
        )

    chapter_meta: List[Dict] = []
    pack_blocks: List[str] = []
    if bridge_text:
        pack_blocks.append(f"【公开前情桥接】\n{bridge_text}\n")
    if glossary_text:
        pack_blocks.append(f"【已登场公开名词/物件速查】\n{glossary_text}\n")

    total_chars = 0
    opening_500 = ""
    for idx, (num, fp) in enumerate(resolved):
        cleaned = strip_frontmatter_and_comments(read_utf8(fp))
        non_ws = re.sub(r"\s+", "", cleaned)
        char_count = len(non_ws)
        total_chars += char_count
        if idx == 0:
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

    # Load filtered persistent reader memories (excluding staged >= min_ch)
    memory_map: Dict[str, str] = {}
    memory_files: Dict[str, str] = {}
    if not args.no_reader_memory and reader_dir is not None:
        for k in personas:
            mt, mpath = load_filtered_reader_memory(reader_dir, k, min_ch)
            if mt:
                memory_map[k] = mt
                memory_files[k] = mpath

    prompts: Dict[str, Dict[str, str]] = {}
    combined_prompt = ""
    if args.mode == "combined":
        combined_prompt = build_combined_prompt(personas, pack_path, memory_map, bool(bridge_text), bool(glossary_text))
        prompts["combined"] = {
            "label": " + ".join(PERSONA_DEFS[k]["label"] for k in personas),
            "prompt": combined_prompt,
        }
    else:
        for k in personas:
            prompts[k] = {
                "label": PERSONA_DEFS[k]["label"],
                "prompt": build_single_persona_prompt(k, pack_path, memory_map.get(k, ""), bool(bridge_text), bool(glossary_text)),
            }

    result = {
        "mode": args.mode,
        "chapters": chapter_meta,
        "chapter_count": len(chapter_meta),
        "first_chapter_num": min_ch,
        "total_chars": total_chars,
        "opening_500_chars": opening_500,
        "bridge_included": bool(bridge_text),
        "glossary_included": bool(glossary_text),
        "reader_memories_loaded": memory_files,
        "pack_path": str(pack_path) if pack_path else "",
        "warnings": warnings,
        "combined_prompt": combined_prompt,
        "subagent_prompts": prompts,
        "reading_text": reading_text if not pack_path else "",
    }

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    print(f"=== Blind Reader Pack Ready (mode={args.mode}) ===")
    ch_labels = ", ".join(c["filename"] for c in chapter_meta)
    print(f"Chapters ({len(chapter_meta)}): {ch_labels} | TotalChars: {total_chars}")
    if memory_files:
        print(f"ReaderMemoriesLoaded ({len(memory_files)}): {', '.join(memory_files.keys())} (staged >= ch{min_ch:03d} filtered)" if min_ch else f"ReaderMemoriesLoaded ({len(memory_files)}): {', '.join(memory_files.keys())}")
    else:
        print("ReaderMemoriesLoaded: none (cold-start)")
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
