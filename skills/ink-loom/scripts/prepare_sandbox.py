#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Slice isolated per-character private cards and scene context for dialogue sandboxing.

Zero third-party dependencies (Python 3.9+ standard library only).
Cross-platform (Windows / macOS / Linux):
  - Supports 3-layer layout (01-macro/characters.md, 02-meso/timeline-state.md,
    02-meso/volNN-beats.md) and legacy flat files (01-characters.md,
    05-timeline-state.md, 02-outline.md).
  - Strips far-future spoiler fields (远期隐藏真相 / 隐藏面 / 远期剧透区) and
    never leaks one actor's private desires or firewall row into another actor's packet.
  - Emits either:
      * --mode single: single-session partitioned sandbox packet (Mode 1, low token)
      * --mode multi : director brief + strictly isolated actor_NN_<name>.md prompts (Mode 2)
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

SPOILER_LINE_RE = re.compile(r"(远期隐藏真相|远期剧透区|隐藏面|宏观/中观私有|微观起草禁读)")
DYNAMIC_LINE_RE = re.compile(r"(当前动态状态|当前位置与状态|当前位置与最终状态)")
PUBLIC_ANCHOR_SPOILER_RE = re.compile(
    r"(本人尚不知情|实际寿龄|三百年|残锋重锻|旧名|本名|化名|隐藏|实则|暗中|真身|绝巅|窥见|前史|本命剑)"
)
CN_DIGITS = {"零": 0, "〇": 0, "一": 1, "二": 2, "两": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}


def read_utf8(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig")


def write_utf8(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def find_first_file(book_dir: Path, *rels: str) -> Optional[Path]:
    for rel in rels:
        p = book_dir / rel
        if p.is_file():
            return p
    return None


def chinese_to_int(s: str) -> Optional[int]:
    s = s.strip()
    if s.isdigit():
        return int(s)
    total = 0
    current = 0
    for ch in s:
        if ch in CN_DIGITS:
            current = CN_DIGITS[ch]
        elif ch == "十":
            total += (current if current else 1) * 10
            current = 0
        elif ch == "百":
            total += (current if current else 1) * 100
            current = 0
        else:
            return None
    return total + current


def clean_cell(raw: str) -> str:
    return re.sub(r"\*\*|`", "", raw).strip()


def split_name_variants(raw: str) -> List[str]:
    stripped = re.sub(r"（.*?）|\(.*?\)|[*`「」『』《》]", "", raw).strip()
    parts = [p.strip() for p in re.split(r"[/、,，\s]+", stripped) if p.strip()]
    return parts


def match_target_name(candidate: str, target: str) -> bool:
    if not candidate or not target:
        return False
    if candidate == target:
        return True
    # Match when compound header includes target or target is explicit alias prefix
    variants = split_name_variants(candidate)
    if target in variants:
        return True
    for m in re.finditer(r"(?:旧名|本名|化名|又名)[：:\s]*([\u4e00-\u9fff]{2,6})", candidate):
        if m.group(1) == target:
            return True
    return False


def strip_spoiler_lines(lines: List[str], strip_dynamic: bool = False) -> List[str]:
    kept: List[str] = []
    skip_indent: Optional[int] = None
    for line in lines:
        indent = len(line) - len(line.lstrip(" "))
        stripped = line.strip()
        if skip_indent is not None:
            if not stripped:
                skip_indent = None
                continue
            if indent > skip_indent:
                continue
            skip_indent = None
        if SPOILER_LINE_RE.search(stripped) or (strip_dynamic and DYNAMIC_LINE_RE.search(stripped)):
            skip_indent = indent
            continue
        kept.append(line)
    # Trim leading/trailing blank lines
    while kept and not kept[0].strip():
        kept.pop(0)
    while kept and not kept[-1].strip():
        kept.pop()
    return kept


def sanitize_public_anchor(raw: str, fallback_name: str = "") -> str:
    """Strip backstage spoiler clauses/parentheticals so opponents only see observable traits."""
    cleaned = re.sub(r"\*\*|`", "", raw).strip()
    # Drop parenthetical spans containing spoiler/omniscience markers
    def _drop_spoiler_paren(m: re.Match) -> str:
        inner = m.group(1)
        return "" if PUBLIC_ANCHOR_SPOILER_RE.search(inner) else m.group(0)
    cleaned = re.sub(r"[（(]([^）)]*)[）)]", _drop_spoiler_paren, cleaned)
    # Split by Chinese/English sentence or semicolon boundaries and drop clauses with spoiler keywords
    clauses = re.split(r"(?<=[。；;！!])", cleaned)
    kept_clauses: List[str] = []
    for cl in clauses:
        st = cl.strip()
        if not st:
            continue
        if PUBLIC_ANCHOR_SPOILER_RE.search(st):
            # Inside a mixed clause, try sub-clause filtering by comma
            sub_parts = [sp.strip() for sp in re.split(r"[，,]", st) if sp.strip()]
            safe_subs = [sp for sp in sub_parts if not PUBLIC_ANCHOR_SPOILER_RE.search(sp)]
            if safe_subs:
                kept_clauses.append("，".join(safe_subs).rstrip("，,") + "。")
            continue
        kept_clauses.append(st)
    result = "".join(kept_clauses).strip()
    result = re.sub(r"^[，,；;。、\s]+", "", result)
    result = re.sub(r"[，,；;、]+([。；;！!])", r"\1", result)
    result = re.sub(r"[，,；;、]{2,}", "，", result)
    if len(result) > 120:
        result = result[:117].rstrip("，,；;") + "…"
    return result or fallback_name


def parse_characters_md(characters_md: Optional[Path], static_only: bool = False) -> List[Dict]:
    """Parse core cards (### ...), important supporting cards (### A. ...), and index table rows."""
    if characters_md is None:
        return []
    lines = read_utf8(characters_md).replace("\r\n", "\n").replace("\r", "\n").split("\n")
    records: List[Dict] = []

    i = 0
    in_rel_table = False
    while i < len(lines):
        s = lines[i].strip()
        if s.startswith("## "):
            in_rel_table = "关系温度" in s or "称呼演进" in s
            i += 1
            continue
        if in_rel_table:
            i += 1
            continue

        # Detailed card heading (### 1. ..., ### A. ..., ### Name)
        hm = re.match(r"^###\s+(?:[A-Za-z0-9]+\.\s*)?([^\r\n]+)$", s)
        if hm:
            header = hm.group(1).strip()
            body: List[str] = []
            j = i + 1
            while j < len(lines):
                ns = lines[j].strip()
                if ns.startswith("## ") or ns.startswith("### ") or ns == "---":
                    break
                body.append(lines[j])
                j += 1
            safe_body = strip_spoiler_lines(body, strip_dynamic=static_only)
            explicit_public = ""
            raw_anchor = ""
            for bl in safe_body:
                st = bl.strip()
                if "公开表象" in st:
                    explicit_public = re.sub(r"^-+\s*\*\*[^*]+\*\*[：:\s]*", "", st).strip()
                    break
                if not raw_anchor and "外在锚点" in st:
                    raw_anchor = re.sub(r"^-+\s*\*\*[^*]+\*\*[：:\s]*", "", st).strip()
            if explicit_public:
                public_anchor = re.sub(r"\*\*|`", "", explicit_public).strip()
            elif raw_anchor:
                public_anchor = sanitize_public_anchor(raw_anchor, fallback_name=re.split(r"[（(]", header, maxsplit=1)[0].strip())
            else:
                m_paren = re.search(r"[（(]([^）)]+)[）)]", header)
                public_anchor = sanitize_public_anchor(m_paren.group(1).strip(), fallback_name=header) if m_paren else header
            records.append(
                {
                    "header": header,
                    "source": characters_md.name,
                    "tier": "card",
                    "public_anchor": public_anchor,
                    "private_lines": safe_body,
                }
            )
            i = j
            continue

        # Index table rows: | **Name** | identity | traits | status | ... |
        if s.startswith("|") and s.endswith("|") and not re.match(r"^\|[\s:\-|]+\|$", s):
            cols = [c.strip() for c in s.strip("|").split("|")]
            if len(cols) >= 4 and cols[0].startswith("**") and cols[0].endswith("**"):
                name_cell = clean_cell(cols[0])
                if name_cell not in ("姓名", "角色名"):
                    identity = clean_cell(cols[1])
                    traits = clean_cell(cols[2])
                    status = clean_cell(cols[3])
                    private_lines = [
                        f"- **身份/阵营**：{identity}",
                        f"- **性格/职业指纹**：{traits}",
                    ]
                    if not static_only:
                        private_lines.append(f"- **当前位置与状态**：{status}")
                    records.append(
                        {
                            "header": name_cell,
                            "source": characters_md.name,
                            "tier": "table",
                            "public_anchor": identity,
                            "private_lines": private_lines,
                        }
                    )
        i += 1
    return records


def parse_volume_limited_cast(beats_md: Optional[Path]) -> List[Dict]:
    """Parse limited supporting-cast cards under `## ...限定配角/本卷配角/单元配角`."""
    if beats_md is None:
        return []
    lines = read_utf8(beats_md).replace("\r\n", "\n").replace("\r", "\n").split("\n")
    in_cast = False
    sec_lines: List[str] = []
    for line in lines:
        s = line.strip()
        if s.startswith("## "):
            in_cast = any(k in s for k in ("限定配角", "本卷配角", "单元配角"))
            continue
        if in_cast:
            sec_lines.append(line)

    records: List[Dict] = []
    i = 0
    while i < len(sec_lines):
        bm = re.match(r"^-\s+\*\*([^*\r\n]+)\*\*([^\r\n]*)$", sec_lines[i])
        if bm and not re.match(r"^\s*[：:]", bm.group(2)):
            name_raw = bm.group(1).strip()
            tail = bm.group(2).strip("：: ")
            sub: List[str] = []
            j = i + 1
            while j < len(sec_lines):
                if re.match(r"^-\s+\*\*", sec_lines[j]) or sec_lines[j].strip().startswith("### "):
                    break
                if sec_lines[j].strip():
                    sub.append(sec_lines[j])
                j += 1
            safe_sub = strip_spoiler_lines(sub)
            anchor = tail
            for sl in safe_sub:
                if "锚点" in sl:
                    anchor = re.sub(r"^\s*-\s*\*\*[^*]+\*\*[：:\s]*", "", sl).strip()
                    break
            records.append(
                {
                    "header": f"{name_raw} {tail}".strip(),
                    "source": beats_md.name,
                    "tier": "volume-limited",
                    "public_anchor": anchor or name_raw,
                    "private_lines": safe_sub,
                }
            )
            i = j
            continue
        i += 1
    return records


def parse_firewall_rows(timeline_md: Optional[Path]) -> List[Dict[str, str]]:
    """Parse character state & information-firewall table from timeline-state.md."""
    if timeline_md is None:
        return []
    lines = read_utf8(timeline_md).replace("\r\n", "\n").replace("\r", "\n").split("\n")
    rows: List[Dict[str, str]] = []
    col_map: Optional[Dict[str, int]] = None
    in_fw_section = False

    for line in lines:
        s = line.strip()
        if s.startswith("## "):
            in_fw_section = ("信息差" in s) or ("防火墙" in s) or ("角色物理状态" in s)
            col_map = None
            continue
        if not in_fw_section:
            continue
        if not (s.startswith("|") and s.endswith("|")):
            if col_map is not None and not s:
                col_map = None
            continue
        if re.match(r"^\|[\s:\-|]+\|$", s):
            continue
        cols = [c.strip() for c in s.strip("|").split("|")]
        if col_map is None:
            # Header detection
            if any("角色" in c for c in cols) and any(("已掌握" in c) or ("情报" in c) for c in cols):
                col_map = {}
                for idx, h in enumerate(cols):
                    if "角色" in h:
                        col_map["name"] = idx
                    elif "位置" in h:
                        col_map["location"] = idx
                    elif "伤势" in h or "体力" in h or "衣着" in h:
                        col_map["condition"] = idx
                    elif "已掌握" in h:
                        col_map["known"] = idx
                    elif "尚不知道" in h or "防火墙" in h:
                        col_map["unknown"] = idx
            continue
        if "name" not in col_map or col_map["name"] >= len(cols):
            continue
        name = clean_cell(cols[col_map["name"]])
        if not name:
            continue
        rows.append(
            {
                "name": name,
                "location": clean_cell(cols[col_map["location"]]) if "location" in col_map and col_map["location"] < len(cols) else "",
                "condition": clean_cell(cols[col_map["condition"]]) if "condition" in col_map and col_map["condition"] < len(cols) else "",
                "known": clean_cell(cols[col_map["known"]]) if "known" in col_map and col_map["known"] < len(cols) else "",
                "unknown": clean_cell(cols[col_map["unknown"]]) if "unknown" in col_map and col_map["unknown"] < len(cols) else "",
            }
        )
    return rows


def find_beats_and_chapter(book_dir: Path, chapter_num: Optional[int], volume_opt: str) -> Tuple[Optional[Path], Dict]:
    candidates: List[Path] = []
    meso_dir = book_dir / "02-meso"
    if volume_opt and meso_dir.is_dir():
        vp = meso_dir / f"{volume_opt.lower()}-beats.md"
        if vp.is_file():
            candidates.append(vp)
    if meso_dir.is_dir():
        candidates.extend(sorted(p for p in meso_dir.glob("vol*-beats.md") if p not in candidates))
    legacy = book_dir / "02-outline.md"
    if legacy.is_file() and legacy not in candidates:
        candidates.append(legacy)

    if chapter_num is None:
        return (candidates[0] if candidates else None), {}

    for bp in candidates:
        lines = read_utf8(bp).replace("\r\n", "\n").replace("\r", "\n").split("\n")
        for i, line in enumerate(lines):
            hm = re.match(r"^###\s+第\s*([0-9零〇一二两三四五六七八九十百]+)\s*章[：:\s]*(.*)$", line.strip())
            if not hm:
                continue
            parsed_num = chinese_to_int(hm.group(1))
            if parsed_num != chapter_num:
                continue
            title = hm.group(2).strip()
            block: List[str] = []
            j = i + 1
            while j < len(lines):
                ns = lines[j].strip()
                if ns.startswith("### ") or ns.startswith("## ") or ns == "---":
                    break
                block.append(lines[j])
                j += 1
            ctx: Dict = {"chapter_num": chapter_num, "title": title, "beats_file": str(bp), "raw_lines": []}
            for bl in block:
                st = bl.strip()
                if not st:
                    continue
                if any(k in st for k in ("POV", "视点人物", "时间锚点", "在场人物", "核心任务", "冲突", "空间动线")):
                    ctx["raw_lines"].append(st)
            return bp, ctx

    return (candidates[0] if candidates else None), {}


def safe_filename_slug(name: str) -> str:
    return re.sub(r'[\\/:*?"<>|\s]+', "_", name).strip("_") or "actor"


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Slice isolated per-character private cards and scene context for dialogue sandboxing."
    )
    parser.add_argument("--book-dir", required=True, help="Book root directory")
    parser.add_argument("--chars", required=True, help="Comma-separated characters in the scene (2-4 recommended)")
    parser.add_argument("--chapter", type=int, default=None, help="Optional chapter number to pull scene beats context")
    parser.add_argument("--volume", default="", help="Optional volume directory name (e.g. vol01) for limited cast lookup")
    parser.add_argument("--arc-name", default="", help="Optional scene/arc title when sandboxing across multiple chapters")
    parser.add_argument("--state-file", default="", help="Optional cross-chapter sandbox-state.md snapshot to resume prior tension")
    parser.add_argument("--mode", choices=("single", "multi"), default="single", help="single (Mode 1) or multi (Mode 2 isolated)")
    parser.add_argument("--static-only", action="store_true", help="Back-test mode: keep static persona only, skip dynamic state and latest firewall")
    parser.add_argument("--hard-outcome", default="", help="Optional explicit required scene outcome boundary")
    parser.add_argument("--forbidden", default="", help="Optional explicit forbidden revelations / actions")
    parser.add_argument("--output-dir", default="", help="Optional directory to save packet / isolated actor files")
    parser.add_argument("--json", action="store_true", help="Output structured JSON")
    args = parser.parse_args(argv)

    book_dir = Path(args.book_dir).resolve()
    if not book_dir.is_dir():
        raise SystemExit(f"ERROR: Book directory not found: {book_dir}")

    char_targets = [c.strip() for c in re.split(r"[,，、]+", args.chars) if c.strip()]
    if not char_targets:
        raise SystemExit("ERROR: --chars must specify at least 1 character")

    warnings: List[str] = []
    if len(char_targets) < 2:
        warnings.append("Fewer than 2 characters specified; dialogue sandbox is intended for 2-4 conflicting actors.")
    elif len(char_targets) > 4:
        warnings.append(f"{len(char_targets)} characters specified (>4 recommended); consider focusing on core 2-4 actors.")

    characters_md = find_first_file(book_dir, "01-macro/characters.md", "01-characters.md")
    timeline_md = find_first_file(book_dir, "02-meso/timeline-state.md", "05-timeline-state.md")
    beats_md, chapter_ctx = find_beats_and_chapter(book_dir, args.chapter, args.volume)

    all_records = parse_characters_md(characters_md, static_only=args.static_only) + parse_volume_limited_cast(beats_md)
    fw_rows = [] if args.static_only else parse_firewall_rows(timeline_md)

    char_slices: List[Dict] = []
    missing_chars: List[str] = []
    for target in char_targets:
        rec = next((r for r in all_records if match_target_name(r["header"], target)), None)
        aliases = {target}
        if rec is not None:
            aliases.update(split_name_variants(rec["header"]))
            for am in re.finditer(r"(?:旧名|本名|化名|又名)[：:\s]*([\u4e00-\u9fff]{2,6})", rec["header"]):
                aliases.add(am.group(1))
        fw = next(
            (row for row in fw_rows if any(match_target_name(row["name"], al) for al in aliases)),
            None,
        )
        if rec is None and fw is None:
            missing_chars.append(target)
        char_slices.append(
            {
                "name": target,
                "found_card": rec is not None,
                "found_firewall": fw is not None,
                "source": rec["source"] if rec else (timeline_md.name if (fw and timeline_md) else ""),
                "tier": rec["tier"] if rec else ("firewall-only" if fw else "missing"),
                "public_anchor": rec["public_anchor"] if rec else target,
                "private_lines": rec["private_lines"] if rec else [],
                "firewall": fw or {},
            }
        )

    state_snapshot = ""
    if args.state_file:
        sf = Path(args.state_file).resolve()
        if not sf.is_file():
            raise SystemExit(f"ERROR: --state-file not found: {sf}")
        state_snapshot = read_utf8(sf).strip()

    # Director brief (sees hard bounds + scene context; does NOT leak far-future spoilers)
    dir_lines = ["### 导演场控简报（沙盒硬边界）"]
    if args.arc_name.strip():
        dir_lines.append(f"- **博弈弧 / 场次名**：{args.arc_name.strip()}")
    if chapter_ctx:
        dir_lines.append(f"- **目标章节**：第 {chapter_ctx['chapter_num']} 章 {chapter_ctx.get('title', '')}".strip())
        for rl in chapter_ctx.get("raw_lines", [])[:8]:
            dir_lines.append(f"  {rl}")
    elif beats_md is None and not args.arc_name.strip():
        dir_lines.append("- **目标章节**：（未找到对应细纲文件，请由导演手动补充场景与硬边界）")
    dir_lines.append(f"- **硬结果边界**：{args.hard_outcome.strip() or '（开戏前请确认本场结束必达状态）'}")
    dir_lines.append(f"- **禁泄/禁越界**：{args.forbidden.strip() or '（严禁越过任何角色信息防火墙或提前泄出远期真相）'}")
    dir_lines.append(f"- **在场角色**：{', '.join(char_targets)}")
    if state_snapshot:
        dir_lines.append("\n#### 跨章场间快照（续演既有张力）\n" + state_snapshot)
    director_brief = "\n".join(dir_lines)

    # Strictly isolated per-actor prompts (Mode 2): NEVER include another actor's private_lines or firewall!
    actor_prompts: Dict[str, str] = {}
    for cs in char_slices:
        name = cs["name"]
        others = [
            f"- {o['name']}（你仅能看到的外在表象）：{o['public_anchor']}"
            for o in char_slices
            if o["name"] != name
        ]
        own_block: List[str] = []
        if cs["private_lines"]:
            own_block.extend(cs["private_lines"])
        else:
            own_block.append("- （未匹配到完整角色卡，请导演补充本场欲求/恐惧与说话方式）")
        fw = cs["firewall"]
        if args.static_only:
            own_block.append("- **动态状态与信息防火墙**：（已启用 `--static-only` 回测模式：已跳过最新账本动态状态，请导演补充该章当时的位置、伤势与已知/未知情报）")
        elif fw:
            if fw.get("location"):
                own_block.append(f"- **当前所在位置**：{fw['location']}")
            if fw.get("condition"):
                own_block.append(f"- **当前身体/资源状态**：{fw['condition']}")
            if fw.get("known"):
                own_block.append(f"- **你明确掌握的情报**：{fw['known']}")
            if fw.get("unknown"):
                own_block.append(f"- **你明确不知道 / 严禁假装知道的事**：{fw['unknown']}")
        else:
            own_block.append("- **信息防火墙**：（未在 timeline-state.md 匹配到专属行，请导演手动核对）")

        actor_prompts[name] = (
            f"现在进行一场封闭角色博弈推演，你只扮演【{name}】，绝对不要替其他角色说话，也不要写小说旁白。\n\n"
            "【你的私有状态（其他角色不可见）】\n"
            + "\n".join(own_block)
            + "\n\n【同场其他人的可见表象（你看不到他们的真实算盘）】\n"
            + ("\n".join(others) if others else "- （无其他角色）")
            + "\n\n【当前场景与刚刚发生的发言/动静】\n"
            + (f"（续演场间快照）\n{state_snapshot}\n" if state_snapshot else "（由场控导演按轮次粘贴到此）\n")
            + "\n请只输出你这一轮的回应，格式严格为：\n"
            f"【{name}】：[≤5字真实意图] 简短台词（可附 ≤10 字关键动作，禁用华丽修辞；允许装傻、打断、答非所问，只要符合你的利益与处境）。"
        )

    # Single-session partitioned packet (Mode 1)
    single_parts = [director_brief, "", "### 角色私有卡（仅按对应角色视野推演，禁止互通情报）"]
    for idx, cs in enumerate(char_slices, start=1):
        single_parts.append(f"\n#### {idx}. {cs['name']}（来源：{cs['source'] or '未找到'}）")
        if cs["private_lines"]:
            single_parts.extend(cs["private_lines"])
        fw = cs["firewall"]
        if args.static_only:
            single_parts.append("- **动态状态与信息防火墙**：（已启用 `--static-only` 回测模式：已跳过最新账本动态状态，请导演补充该章当时的位置、伤势与已知/未知情报）")
        else:
            if fw.get("known"):
                single_parts.append(f"- **已掌握情报**：{fw['known']}")
            if fw.get("unknown"):
                single_parts.append(f"- **未知情报（防火墙）**：{fw['unknown']}")
    single_parts.append(
        "\n**推演要求**：按 5 条硬规则推演 12–24 句极简剧本（格式：`角色：[≤5字意图] 台词`），"
        "结束后先列出最值得保留的 3–5 处交锋火花，待作者确认后再按 4 步转译为目标文风正文。"
    )
    single_packet = "\n".join(single_parts)

    written_files: List[str] = []
    if args.output_dir:
        out_dir = Path(args.output_dir).resolve()
        out_dir.mkdir(parents=True, exist_ok=True)
        if args.mode == "single":
            sp = out_dir / "sandbox_packet.md"
            write_utf8(sp, single_packet + "\n")
            written_files.append(str(sp))
        else:
            dp = out_dir / "director_brief.md"
            write_utf8(dp, director_brief + "\n")
            written_files.append(str(dp))
            for idx, (cname, prompt_txt) in enumerate(actor_prompts.items(), start=1):
                ap = out_dir / f"actor_{idx:02d}_{safe_filename_slug(cname)}.md"
                write_utf8(ap, prompt_txt + "\n")
                written_files.append(str(ap))

    result = {
        "book_dir": str(book_dir),
        "mode": args.mode,
        "static_only": bool(args.static_only),
        "characters": char_slices,
        "missing_characters": missing_chars,
        "chapter_context": chapter_ctx,
        "warnings": warnings,
        "director_brief": director_brief,
        "actor_prompts": actor_prompts,
        "single_session_packet": single_packet if args.mode == "single" else "",
        "written_files": written_files,
    }

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    print(f"=== Dialogue Sandbox Packet Ready (mode={args.mode}) ===")
    print(f"Characters ({len(char_slices)}): {', '.join(char_targets)}")
    if missing_chars:
        print(f"[WARN] Missing cards/firewall rows for: {', '.join(missing_chars)}")
    for w in warnings:
        print(f"[WARN] {w}")
    if written_files:
        print("Written files:")
        for wf in written_files:
            print(f"  - {wf}")
    else:
        print("\n" + (single_packet if args.mode == "single" else director_brief))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
