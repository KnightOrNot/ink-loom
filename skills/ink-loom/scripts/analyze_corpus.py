#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Analyze Chinese .txt reference novels for quantitative prose metrics and stratified sampling.

Zero third-party dependencies (Python 3.9+ standard library only).
Auto-detects UTF-8 BOM, UTF-16 LE/BE, strict UTF-8, and GB18030 encodings.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import re
import sys
from pathlib import Path
from typing import Dict, List, Tuple

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

DIALOGUE_RE = re.compile(r"“[^”\r\n]*”|「[^」\r\n]*」|『[^』\r\n]*』|\"[^\"\r\n]+\"")
SENTENCE_SPLIT_RE = re.compile(r"[。！？!?]+[”」』’\)）]*")
SENTENCE_STRIP_RE = re.compile(r"[\s\"“”「」『』。，,；;：:、（）()]+")
SCENE_BREAK_RE = re.compile(r"^([-*_]\s*){3,}$")
HEADING_NUM = r"[0-9０-９零〇一二三四五六七八九十百千万两壹贰叁肆伍陆柒捌玖拾]+"
CHAPTER_HEADING_RE = re.compile(
    rf"^(?:={{2,}}\s*|☆、\s*)?"
    rf"(?:第{HEADING_NUM}"
    rf"(?:章(?:$|[\s　:：、\-—\.·|]|[^。，；]{{1,20}}$)|[节卷回集幕](?:$|[\s　:：、\-—\.·|]))"
    rf"|Chapter\s+\d+(?:\b|$)"
    rf"|(?:楔子|序章|序幕|终章|尾声|番外)(?:$|[\s　:：、\-—]))"
)
SAFE_NAME_RE = re.compile(r'[\\/:*?"<>|]')


def read_text_auto_encoding(file_path: Path) -> Tuple[str, str]:
    data = file_path.read_bytes()
    if not data:
        return "", "empty"
    if data.startswith(b"\xef\xbb\xbf"):
        return data[3:].decode("utf-8", errors="replace"), "utf8-bom"
    if data.startswith(b"\xff\xfe"):
        return data[2:].decode("utf-16-le", errors="replace"), "utf16-le"
    if data.startswith(b"\xfe\xff"):
        return data[2:].decode("utf-16-be", errors="replace"), "utf16-be"
    try:
        return data.decode("utf-8", errors="strict"), "utf8"
    except UnicodeDecodeError:
        return data.decode("gb18030", errors="replace"), "gb18030"


def write_utf8_no_bom(file_path: Path, content: str) -> None:
    file_path.parent.mkdir(parents=True, exist_ok=True)
    file_path.write_text(content, encoding="utf-8", newline="\n")


def percentile(sorted_values: List[float], p: float) -> float:
    if not sorted_values:
        return 0.0
    if len(sorted_values) == 1:
        return round(sorted_values[0], 2)
    idx = (len(sorted_values) - 1) * p
    lo = math.floor(idx)
    hi = math.ceil(idx)
    if lo == hi:
        return round(sorted_values[lo], 2)
    val = sorted_values[lo] + (sorted_values[hi] - sorted_values[lo]) * (idx - lo)
    return round(val, 2)


def distribution_stats(values: List[float]) -> Dict[str, float | int]:
    if not values:
        return {
            "count": 0,
            "min": 0,
            "p25": 0,
            "median": 0,
            "p75": 0,
            "p90": 0,
            "max": 0,
            "mean": 0,
        }
    s = sorted(values)
    return {
        "count": len(s),
        "min": round(s[0], 2),
        "p25": percentile(s, 0.25),
        "median": percentile(s, 0.50),
        "p75": percentile(s, 0.75),
        "p90": percentile(s, 0.90),
        "max": round(s[-1], 2),
        "mean": round(sum(s) / len(s), 2),
    }


def is_chapter_heading(line: str) -> bool:
    trimmed = line.strip()
    if not trimmed or len(trimmed) > 45:
        return False
    if re.match(r"^#+\s+", trimmed):
        return True
    if any(ch in trimmed for ch in "。，；"):
        return False
    return bool(CHAPTER_HEADING_RE.match(trimmed))


def analyze_novel_text(text: str, book_name: str, encoding_name: str) -> Dict:
    norm = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = norm.split("\n")

    chapters = 0
    paragraphs: List[str] = []
    para_lengths: List[float] = []
    sentence_lengths: List[float] = []

    total_non_ws = 0
    dialogue_chars = 0
    dialogue_para_count = 0

    excl_count = 0
    q_count = 0
    dash_count = 0
    ellipsis_count = 0

    for raw_line in lines:
        line = raw_line.strip()
        if not line or SCENE_BREAK_RE.match(line):
            continue
        if is_chapter_heading(line):
            chapters += 1
            continue

        paragraphs.append(line)
        clean_line = re.sub(r"\s+", "", line)
        line_len = len(clean_line)
        if line_len == 0:
            continue

        total_non_ws += line_len
        para_lengths.append(float(line_len))

        d_matches = DIALOGUE_RE.findall(line)
        if d_matches:
            dialogue_para_count += 1
            for m in d_matches:
                dialogue_chars += len(re.sub(r"\s+", "", m))

        excl_count += len(re.findall(r"[！!]", line))
        q_count += len(re.findall(r"[？?]", line))
        dash_count += line.count("——")
        ellipsis_count += len(re.findall(r"(……|\.\.\.)", line))

        for part in SENTENCE_SPLIT_RE.split(line):
            s_clean = SENTENCE_STRIP_RE.sub("", part)
            if s_clean:
                sentence_lengths.append(float(len(s_clean)))

    sent_stats = distribution_stats(sentence_lengths)
    para_stats = distribution_stats(para_lengths)

    short_sent = sum(1 for sl in sentence_lengths if sl <= 12)
    long_sent = sum(1 for sl in sentence_lengths if sl >= 35)
    short_para = sum(1 for pl in para_lengths if pl <= 30)
    long_para = sum(1 for pl in para_lengths if pl >= 120)

    sent_denom = max(1, len(sentence_lengths))
    para_denom = max(1, len(para_lengths))
    per_1k = max(0.001, total_non_ws / 1000.0)

    return {
        "book_name": book_name,
        "detected_encoding": encoding_name,
        "detected_chapters": chapters,
        "total_non_ws_chars": total_non_ws,
        "paragraph_count": len(paragraphs),
        "sentence_count": len(sentence_lengths),
        "sentence_length": sent_stats,
        "paragraph_length": para_stats,
        "short_sentence_ratio": round(short_sent / sent_denom, 4),
        "long_sentence_ratio": round(long_sent / sent_denom, 4),
        "short_paragraph_ratio": round(short_para / para_denom, 4),
        "long_paragraph_ratio": round(long_para / para_denom, 4),
        "dialogue_char_ratio": round(dialogue_chars / max(1, total_non_ws), 4),
        "dialogue_paragraph_ratio": round(dialogue_para_count / para_denom, 4),
        "punctuation_per_1k": {
            "exclamation": round(excl_count / per_1k, 2),
            "question": round(q_count / per_1k, 2),
            "em_dash": round(dash_count / per_1k, 2),
            "ellipsis": round(ellipsis_count / per_1k, 2),
        },
        "_paragraphs": paragraphs,
    }


def excerpt_at(paragraphs: List[str], start_idx: int, max_chars: int) -> str:
    if not paragraphs:
        return ""
    buf: List[str] = []
    chars = 0
    for i in range(max(0, start_idx), len(paragraphs)):
        p = paragraphs[i]
        buf.append(p)
        chars += len(p)
        if chars >= max_chars:
            break
    return "\n\n".join(buf).strip()


def find_highest_dialogue_index(paragraphs: List[str], window_size: int = 25) -> int:
    if len(paragraphs) <= window_size:
        return 0
    best_idx = 0
    best_score = -1
    for i in range(0, len(paragraphs) - window_size + 1, 5):
        score = sum(1 for j in range(window_size) if DIALOGUE_RE.search(paragraphs[i + j]))
        if score > best_score:
            best_score = score
            best_idx = i
    return best_idx


def write_sample_pack(analysis: Dict, out_dir: Path, max_chars: int) -> None:
    paras = analysis["_paragraphs"]
    total = len(paras)
    if total == 0:
        return

    idx20 = math.floor(total * 0.20)
    idx50 = math.floor(total * 0.50)
    idx80 = math.floor(total * 0.80)
    idx_dlg = find_highest_dialogue_index(paras, window_size=25)

    lines = [
        f"# Sample Pack: {analysis['book_name']}",
        "",
        f"- Encoding: `{analysis['detected_encoding']}` | Non-WS Chars: {analysis['total_non_ws_chars']} | Chapters: {analysis['detected_chapters']}",
        f"- Sentence Median: {analysis['sentence_length']['median']} (Short <=12: {analysis['short_sentence_ratio']*100:.1f}%, Long >=35: {analysis['long_sentence_ratio']*100:.1f}%)",
        f"- Paragraph Median: {analysis['paragraph_length']['median']} | Dialogue Char Ratio: {analysis['dialogue_char_ratio']*100:.1f}%",
        "",
        "## 1. Opening (0%)",
        excerpt_at(paras, 0, max_chars),
        "",
        "## 2. Early-Mid (20%)",
        excerpt_at(paras, idx20, max_chars),
        "",
        "## 3. Midpoint (50%)",
        excerpt_at(paras, idx50, max_chars),
        "",
        f"## 4. Peak Dialogue Window (Para #{idx_dlg})",
        excerpt_at(paras, idx_dlg, max_chars),
        "",
        "## 5. Late Climax/Wrap (80%)",
        excerpt_at(paras, idx80, max_chars),
        "",
    ]
    safe_name = SAFE_NAME_RE.sub("_", analysis["book_name"])
    write_utf8_no_bom(out_dir / f"{safe_name}_samples.md", "\n".join(lines))


def build_recommended_targets(book_results: List[Dict]) -> Dict:
    valid = [b for b in book_results if b["sentence_count"] > 0]
    if not valid:
        return {
            "sentence_length_median_range": [12, 22],
            "paragraph_length_median_range": [25, 65],
            "short_sentence_ratio_min": 0.20,
            "long_sentence_ratio_max": 0.25,
            "dialogue_char_ratio_range": [0.15, 0.55],
            "exclamation_per_1k_max": 5.0,
        }

    avg_sent_med = sum(float(b["sentence_length"]["median"]) for b in valid) / len(valid)
    avg_para_med = sum(float(b["paragraph_length"]["median"]) for b in valid) / len(valid)
    avg_short = sum(float(b["short_sentence_ratio"]) for b in valid) / len(valid)
    avg_long = sum(float(b["long_sentence_ratio"]) for b in valid) / len(valid)
    min_dlg = min(float(b["dialogue_char_ratio"]) for b in valid)
    max_dlg = max(float(b["dialogue_char_ratio"]) for b in valid)
    max_excl = max(float(b["punctuation_per_1k"]["exclamation"]) for b in valid)

    sent_min = max(6.0, round(avg_sent_med * 0.75, 1))
    sent_max = max(round(sent_min + 4.0, 1), round(avg_sent_med * 1.25, 1))
    para_min = max(12.0, round(avg_para_med * 0.70, 1))
    para_max = max(round(para_min + 8.0, 1), round(avg_para_med * 1.35, 1))

    return {
        "sentence_length_median_range": [sent_min, sent_max],
        "paragraph_length_median_range": [para_min, para_max],
        "short_sentence_ratio_min": round(max(0.03, avg_short * 0.70), 3),
        "long_sentence_ratio_max": min(0.80, round(avg_long * 1.40 + 0.05, 3)),
        "dialogue_char_ratio_range": [
            round(max(0.0, min_dlg * 0.70), 3),
            min(0.90, round(max_dlg * 1.30 + 0.05, 3)),
        ],
        "exclamation_per_1k_max": max(3.0, round(max_excl * 1.35 + 1.0, 1)),
    }


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Analyze Chinese .txt reference novels for quantitative prose metrics and stratified sampling."
    )
    parser.add_argument("--input-path", default="corpus", help="Input .txt file or directory (default: corpus)")
    parser.add_argument("--output-json", default="", help="Optional output path for JSON metrics")
    parser.add_argument("--samples-dir", default="", help="Optional output directory for stratified sample packs")
    parser.add_argument("--sample-chars", type=int, default=3500, help="Approx chars per sample window (default: 3500)")
    args = parser.parse_args(argv)

    input_path = Path(args.input_path).resolve()
    if not input_path.exists():
        print(f"ERROR: InputPath not found: {input_path}", file=sys.stderr)
        return 1

    if input_path.is_dir():
        input_root = input_path
        files = sorted(
            (p for p in input_path.rglob("*") if p.is_file() and p.suffix.lower() == ".txt"),
            key=lambda p: str(p).lower(),
        )
    else:
        input_root = input_path.parent
        files = [input_path]

    if not files:
        print(f"ERROR: No .txt files found under: {input_path}", file=sys.stderr)
        return 1

    samples_dir = Path(args.samples_dir).resolve() if args.samples_dir else None
    book_results: List[Dict] = []

    for f in files:
        text, enc = read_text_auto_encoding(f)
        rel_dir = f.parent.relative_to(input_root)
        stem = f.stem
        if str(rel_dir) in (".", ""):
            book_name = stem
        else:
            prefix = "_".join(rel_dir.parts)
            book_name = f"{prefix}_{stem}"
        res = analyze_novel_text(text, book_name, enc)
        if samples_dir is not None:
            write_sample_pack(res, samples_dir, args.sample_chars)
        res.pop("_paragraphs", None)
        book_results.append(res)

    recommended = build_recommended_targets(book_results)
    now_iso = dt.datetime.now(dt.timezone.utc).astimezone().isoformat(timespec="seconds")
    payload = {
        "profile": "extracted",
        "generated_at": now_iso,
        "source_books": [b["book_name"] for b in book_results],
        "recommended_targets": recommended,
        "books": book_results,
    }

    if args.output_json:
        out_json = Path(args.output_json).resolve()
        write_utf8_no_bom(out_json, json.dumps(payload, ensure_ascii=False, indent=2) + "\n")

    print("=== Corpus Analysis Summary ===")
    for b in book_results:
        print(
            f"Book: {b['book_name']} | Enc: {b['detected_encoding']} | Ch: {b['detected_chapters']} "
            f"| Chars: {b['total_non_ws_chars']} | SentMed: {b['sentence_length']['median']} "
            f"| ParaMed: {b['paragraph_length']['median']} | DlgRatio: {b['dialogue_char_ratio']*100:.1f}% "
            f"| Excl/1k: {b['punctuation_per_1k']['exclamation']}"
        )
    print(
        f"Recommended Targets -> SentMed: {recommended['sentence_length_median_range'][0]}-{recommended['sentence_length_median_range'][1]} "
        f"| ParaMed: {recommended['paragraph_length_median_range'][0]}-{recommended['paragraph_length_median_range'][1]} "
        f"| MinShortSent: {recommended['short_sentence_ratio_min']*100:.1f}% "
        f"| MaxLongSent: {recommended['long_sentence_ratio_max']*100:.1f}% "
        f"| Dlg: {recommended['dialogue_char_ratio_range'][0]*100:.1f}%-{recommended['dialogue_char_ratio_range'][1]*100:.1f}% "
        f"| MaxExcl/1k: {recommended['exclamation_per_1k_max']}"
    )
    if args.output_json:
        print(f"Saved JSON: {Path(args.output_json).resolve()}")
    if samples_dir is not None:
        print(f"Saved Samples: {samples_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
