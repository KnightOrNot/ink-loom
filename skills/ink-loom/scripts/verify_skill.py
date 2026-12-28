#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""One-click self-check and end-to-end regression suite for the ink-loom Skill repository.

Zero third-party dependencies (Python 3.9+ standard library only).
Checks:
  1. All scripts/*.py compile cleanly via py_compile and no leftover *.ps1 scripts exist.
  2. All *.json files parse cleanly and key resource files contain required top-level fields.
  3. All Markdown relative links inside the repository resolve to existing paths (BrokenLinks == 0).
  4. Active Markdown docs contain no stale .ps1 invocations or deleted flat-layout paths.
  5. End-to-end regression smoke tests in a temporary directory for:
     - analyze_corpus.py (UTF-8 + GB18030 dual-encoding + sample packs)
     - style_lint.py (3-layer + legacy profile, AI cliches, local cliches, punctuation balance,
       half-width leakage, unanchored dialogue, character name typo radar, local repetition radar,
       timeline anchor pre-check, clean chapter PASS)
     - export_book.py (--list-templates, 3-layer multi-volume .txt, legacy flat .txt, PDF AUTHOR_REQUIRED exit 2)
     - scan_knowledge.py (baseline scan + --knowledge-dir + --new-only diffing)
"""

from __future__ import annotations

import json
import py_compile
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import List, Tuple

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPT_DIR.parent
REPO_ROOT = SKILL_DIR.parent.parent  # .agents/ or repo root ink-loom/

LINK_RE = re.compile(r"\]\(([^)#]+)(?:#[^)]*)?\)")
STALE_PATH_RE = re.compile(
    r"longform-workflow\.md|references/narrative-craft\.md|01-characters\.md|02-outline\.md"
    r"|03-foreshadowing\.md|04-chapter-log\.md|05-timeline-state\.md"
    r"|(?:analyze_corpus|style_lint|export_book|scan_knowledge)\.ps1"
)


def run_py(script_name: str, args: List[str], cwd: Path | None = None) -> subprocess.CompletedProcess:
    cmd = [sys.executable, str(SCRIPT_DIR / script_name), *args]
    return subprocess.run(
        cmd,
        cwd=str(cwd) if cwd else None,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=30,
    )


def check_scripts() -> Tuple[bool, str]:
    py_files = sorted(SCRIPT_DIR.glob("*.py"))
    ps1_files = sorted(SCRIPT_DIR.glob("*.ps1"))
    if not py_files:
        return False, "No .py scripts found in scripts/"
    if ps1_files:
        return False, f"Unexpected leftover .ps1 scripts: {[p.name for p in ps1_files]}"
    for pf in py_files:
        try:
            py_compile.compile(str(pf), doraise=True)
        except py_compile.PyCompileError as exc:
            return False, f"Compile error in {pf.name}: {exc}"
    return True, f"Compiled {len(py_files)} Python scripts; 0 leftover .ps1 files"


def check_jsons() -> Tuple[bool, str]:
    json_files = sorted(
        p for p in REPO_ROOT.rglob("*.json") if ".git" not in p.parts
    )
    if not json_files:
        return False, "No .json files found"
    for jf in json_files:
        try:
            data = json.loads(jf.read_text(encoding="utf-8-sig"))
        except Exception as exc:
            return False, f"Invalid JSON {jf}: {exc}"
        if jf.name in ("ai_cliches.json", "knowledge_seeds.json", "local-cliches-template.json"):
            if not isinstance(data.get("categories"), list):
                return False, f"Missing 'categories' list in {jf}"
        elif jf.name == "metrics.json":
            if not isinstance(data.get("recommended_targets"), dict):
                return False, f"Missing 'recommended_targets' dict in {jf}"
    return True, f"Validated {len(json_files)} JSON files"


def check_markdown_links() -> Tuple[bool, str]:
    md_files = sorted(
        p for p in REPO_ROOT.rglob("*.md") if ".git" not in p.parts
    )
    broken: List[str] = []
    for mf in md_files:
        text = mf.read_text(encoding="utf-8-sig")
        for m in LINK_RE.finditer(text):
            target = m.group(1).strip()
            if not target or target.startswith(("http://", "https://", "mailto:", "file:")):
                continue
            if "<" in target or ">" in target:
                continue
            resolved = (mf.parent / target).resolve()
            if not resolved.exists():
                broken.append(f"{mf.relative_to(REPO_ROOT)} -> {target}")
    if broken:
        return False, f"Broken links ({len(broken)}):\n  " + "\n  ".join(broken)
    return True, f"Checked {len(md_files)} Markdown files; BrokenLinks=0"


def check_stale_refs() -> Tuple[bool, str]:
    md_files = sorted(
        p
        for p in REPO_ROOT.rglob("*.md")
        if ".git" not in p.parts and p.name != "CHANGELOG.md"
    )
    hits: List[str] = []
    for mf in md_files:
        for idx, line in enumerate(mf.read_text(encoding="utf-8-sig").splitlines(), start=1):
            if STALE_PATH_RE.search(line):
                hits.append(f"{mf.relative_to(REPO_ROOT)}:{idx}: {line.strip()}")
    if hits:
        return False, f"Stale references ({len(hits)}):\n  " + "\n  ".join(hits)
    return True, f"Scanned {len(md_files)} active Markdown files; StaleRefs=0"


def check_end_to_end() -> Tuple[bool, str]:
    with tempfile.TemporaryDirectory(prefix="ink-loom-verify-") as tmp_dir:
        tmp = Path(tmp_dir)

        # 1. analyze_corpus.py (UTF-8 + GB18030)
        corpus_dir = tmp / "corpus"
        corpus_dir.mkdir()
        sample_novel = (
            "第一章 寒雨\n\n"
            "夜雨敲打着破旧的木窗。他坐在桌边没说话。\n\n"
            "“你终于来了。”她说，“等你好久了。”\n\n"
            "炉火啪地响了一声。屋里又安静下来。\n\n"
            "第二章 归途\n\n"
            "天亮时雪停了。山道上留着一行极浅的脚印。\n\n"
            "“走吧。”他提起灯笼，“再晚就赶不上渡船了。”\n"
        )
        (corpus_dir / "utf8_sample.txt").write_text(sample_novel, encoding="utf-8")
        (corpus_dir / "gb_sample.txt").write_bytes(sample_novel.encode("gb18030"))
        out_json = tmp / "metrics_out.json"
        samples_dir = tmp / "samples"
        r = run_py(
            "analyze_corpus.py",
            ["--input-path", str(corpus_dir), "--output-json", str(out_json), "--samples-dir", str(samples_dir), "--sample-chars", "200"],
        )
        if r.returncode != 0 or not out_json.is_file():
            return False, f"analyze_corpus.py failed: rc={r.returncode} stderr={r.stderr}"
        m_data = json.loads(out_json.read_text(encoding="utf-8"))
        if len(m_data.get("books", [])) != 2 or not (samples_dir / "utf8_sample_samples.md").is_file():
            return False, "analyze_corpus.py output missing books or sample pack"

        # 2. style_lint.py (3-layer book + enhanced checks + clean PASS + legacy profile)
        book_3l = tmp / "book3l"
        (book_3l / "01-macro").mkdir(parents=True)
        (book_3l / "02-meso").mkdir(parents=True)
        (book_3l / "03-micro" / "chapters" / "vol01").mkdir(parents=True)
        (book_3l / "03-micro" / "chapters" / "vol02").mkdir(parents=True)
        (book_3l / "01-macro" / "bible.md").write_text("# 《测试书名》设定集\n", encoding="utf-8")
        (book_3l / "01-macro" / "characters.md").write_text(
            "### 1. 谢明璇（女主）\n\n### 2. 宋不器（旧名：陆长庚）\n\n| **陈青梧** | 寒门 |\n",
            encoding="utf-8",
        )
        (book_3l / "02-meso" / "timeline-state.md").write_text(
            "| ch001 | 十月十八 | 剩 13 日 | 北境 | 夜 | 三百里 |\n",
            encoding="utf-8",
        )

        # Clean chapter -> PASS with preset metrics
        clean_ch = book_3l / "03-micro" / "chapters" / "vol01" / "ch001.md"
        clean_ch.write_text(
            "---\nchapter: 1\ntitle: 雨夜\nvolume: 第一卷\n---\n\n"
            "# 第一章 雨夜\n\n"
            "十月十八的雨下得很密。\n\n"
            "宋不器坐在檐下擦铜印。\n\n"
            "“三百里外传来消息了。”谢明璇跨过门槛。\n\n"
            "“嗯。”他停了手。\n\n\n"
            "---\n\n\n"
            "灯影晃动。茶汤凉透。\n\n"
            "“冬朔前剩 13 日。”她把信压在案上，“你不打算走？”\n\n"
            "“走去哪儿？”宋不器抬眼，“雨还没停。”\n",
            encoding="utf-8",
        )
        preset_dir = SKILL_DIR / "references" / "presets" / "balanced-literary"
        r = run_py("style_lint.py", ["--chapter", str(clean_ch), "--profile-dir", str(preset_dir), "--json"])
        if r.returncode != 0:
            return False, f"style_lint.py clean chapter failed: rc={r.returncode} stderr={r.stderr}"
        clean_res = json.loads(r.stdout)
        if clean_res["high_issues"] != 0 or clean_res["characters_loaded"] < 3 or not clean_res["timeline_loaded"]:
            return False, f"style_lint.py clean check unexpected: {clean_res}"
        statuses = {a["value"]: a["status"] for a in clean_res["timeline_anchors"]}
        if statuses.get("十月十八") != "logged" or statuses.get("三百里") != "logged":
            return False, f"style_lint.py timeline ledger check failed: {statuses}"

        # Buggy chapter -> trigger cliches + unclosed quote + half-width punct + typo + repetition + new date
        bad_ch = book_3l / "03-micro" / "chapters" / "vol02" / "ch002.md"
        bad_ch.write_text(
            "---\nchapter: 2\ntitle: 破绽\nvolume: 第二卷\n---\n\n"
            "# 第二章 破绽\n\n"
            "十一月初五，他嘴角勾起一抹弧度，心里五味杂陈。\n\n"
            "“门外有人。\n\n"
            "谢明旋走过来,冷声道：这盏青铜古灯很沉，这盏青铜古灯很冷，这盏青铜古灯很旧，这盏青铜古灯很亮，这盏青铜古灯很怪。\n\n"
            "他心里明白。\n\n"
            "---\n\n"
            "屋檐外的秋雨淅淅沥沥下了很久，远处的石桥隐没在浓白水雾里，廊下挂着的油纸灯笼被山风吹得来回摇晃，发出轻微的竹骨摩擦声。\n\n"
            + ("“嗯。”\n\n" * 6),
            encoding="utf-8",
        )
        local_cliches = tmp / "local_cliches.json"
        local_cliches.write_text(
            json.dumps(
                {
                    "categories": [
                        {
                            "category": "local_test",
                            "label": "Local Test",
                            "severity": "HIGH",
                            "max_allowed": 0,
                            "hint": "test",
                            "patterns": ["心里明白"],
                        }
                    ]
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        r = run_py(
            "style_lint.py",
            ["--chapter", str(bad_ch), "--profile-dir", str(preset_dir), "--local-cliches", str(local_cliches), "--json"],
        )
        if r.returncode != 0:
            return False, f"style_lint.py bad chapter failed: rc={r.returncode} stderr={r.stderr}"
        bad_res = json.loads(r.stdout)
        if bad_res["verdict"] != "NEEDS_REVISION":
            return False, f"Expected NEEDS_REVISION for bad chapter, got {bad_res['verdict']}"
        if not any(h["category"] == "local_test" for h in bad_res["cliche_hits"]):
            return False, "local_cliches merge did not trigger"
        if not any("Unclosed 双引号" in w for w in bad_res["punctuation_warnings"]):
            return False, f"Unclosed quote not caught: {bad_res['punctuation_warnings']}"
        if not any("Half-width punctuation" in w for w in bad_res["punctuation_warnings"]):
            return False, f"Half-width punctuation not caught: {bad_res['punctuation_warnings']}"
        if not any("consecutive pure dialogue" in w for w in bad_res["punctuation_warnings"]):
            return False, f"Pure dialogue run not caught: {bad_res['punctuation_warnings']}"
        if not any("Scene divider" in w and "2 blank lines" in w for w in bad_res["punctuation_warnings"]):
            return False, f"Scene divider double-blank-line check not caught: {bad_res['punctuation_warnings']}"
        if not any("谢明旋" in w and "谢明璇" in w for w in bad_res["name_typo_warnings"]):
            return False, f"Character typo not caught: {bad_res['name_typo_warnings']}"
        if not any("青铜古灯" in w for w in bad_res["local_repetition_warnings"]):
            return False, f"Local repetition not caught: {bad_res['local_repetition_warnings']}"
        if not any(a["value"] == "十一月初五" and a["status"] == "new" for a in bad_res["timeline_anchors"]):
            return False, f"New timeline anchor not flagged: {bad_res['timeline_anchors']}"

        # Legacy flat profile metrics.json check
        legacy_prof = tmp / "legacy_prof"
        legacy_prof.mkdir()
        (legacy_prof / "metrics.json").write_text(
            (preset_dir / "03-micro" / "metrics.json").read_text(encoding="utf-8"),
            encoding="utf-8",
        )
        r = run_py("style_lint.py", ["--chapter", str(clean_ch), "--profile-dir", str(legacy_prof), "--json"])
        if r.returncode != 0:
            return False, f"Legacy profile metrics.json fallback failed: {r.stderr}"

        # 2b. Genre-agnostic modern-urban cross-chapter fatigue (residual whitelist + actor proximity + [INFO]) & dialogue emotion-tag checks
        modern_root = tmp / "modern_book"
        (modern_root / "01-macro").mkdir(parents=True)
        (modern_root / "02-meso").mkdir(parents=True)
        modern_dir = modern_root / "03-micro" / "chapters" / "vol01"
        modern_dir.mkdir(parents=True)
        (modern_root / "01-macro" / "characters.md").write_text(
            "### 1. 林周（主角）\n\n### 2. 陈默（对手）\n",
            encoding="utf-8",
        )
        (modern_root / "02-meso" / "timeline-state.md").write_text(
            "## 1. 时间线与倒计时总表\n\n"
            "| 章节范围 | 日期 | 倒计时 | 当前主要地点 | 天气 / 昼夜 | 备注 |\n"
            "| :--- | :--- | :--- | :--- | :--- | :--- |\n"
            "| ch001 | 周一 | — | 会议室 | 暴雨夜 | — |\n",
            encoding="utf-8",
        )
        (modern_root / "02-meso" / "vol01-beats.md").write_text(
            "# 第一卷细纲：玻璃塔\n\n"
            "### 第 4 章：《交锋》\n"
            "- **POV 与时空**：林周；暴雨夜，会议室\n",
            encoding="utf-8",
        )
        for idx in range(1, 5):
            if idx < 4:
                body = (
                    f"# 第{idx}章 会议\n\n"
                    "暴雨敲打着会议室的玻璃窗。林周推了推眼镜，抿了口咖啡，把报表放到玻璃桌上。\n\n"
                    "暴雨还没停，会议室里很闷。林周又推了推眼镜，再次抿了口咖啡。\n\n"
                    "“预算核准了。”他说。\n\n"
                    "会议室灯管嗡嗡作响，暴雨斜扫窗沿。林周第三次推了推眼镜，觉得抿了口咖啡也压不住困意。\n"
                )
            else:
                body = (
                    "# 第4章 交锋\n\n"
                    "暴雨砸在会议室的幕墙上。林周推了推眼镜，抿了口咖啡，盯着屏幕上的数字。\n\n"
                    "“方案不能再拖了。”林周平静地说。\n\n"
                    "“你凭什么拍板？”陈默冷冷地问。\n\n"
                    "“就凭账本在我手里。”林周声音低沉。\n\n"
                    "“那你试试看。”陈默语气冰冷。\n\n"
                    "会议室安静了两秒，窗外暴雨如注。林周又推了推眼镜，顺手抿了口咖啡。\n\n"
                    "“明天早上九点交接。”林周补充道。\n\n"
                    "“行。”陈默起身收拾电脑。\n\n"
                    "会议室静下来，暴雨未歇。他又推了推眼镜，把最后一口抿了口咖啡咽下去。\n"
                )
            (modern_dir / f"ch00{idx}.md").write_text(body, encoding="utf-8")
        r = run_py("style_lint.py", ["--chapter", str(modern_dir / "ch004.md"), "--json"])
        if r.returncode != 0:
            return False, f"style_lint.py modern cross-chapter test failed: {r.stderr}"
        mod_res = json.loads(r.stdout)
        fatigue_items = mod_res.get("cross_chapter_fatigue", [])
        fatigue_phrases = [f["phrase"] for f in fatigue_items]
        if any(scene_w in fatigue_phrases for scene_w in ("会议室", "暴雨")):
            return False, f"Residual scene whitelist failed to filter 会议室/暴雨: {fatigue_phrases}"
        if not any("眼镜" in p or "推了推" in p for p in fatigue_phrases):
            return False, f"Cross-chapter fatigue failed to catch modern tic (推了推眼镜): {fatigue_phrases}"
        if not any("咖啡" in p for p in fatigue_phrases):
            return False, f"Cross-chapter fatigue failed to catch modern tic (抿了口咖啡): {fatigue_phrases}"
        if any(f.get("severity") != "INFO" for f in fatigue_items):
            return False, f"Cross-chapter fatigue should stay advisory [INFO]: {fatigue_items}"
        if not any(f.get("actor_hits", 0) > 0 and f.get("focus") == "actor" for f in fatigue_items):
            return False, f"Actor-proximity weighting failed: {fatigue_items}"
        if mod_res["dialogue_emotion_tag_stats"]["ratio"] < 0.30 or not mod_res["characterization_warnings"]:
            return False, f"Dialogue emotion-tag check failed: {mod_res['dialogue_emotion_tag_stats']} / {mod_res['characterization_warnings']}"

        # 2c. Four-tier character loading: active important supporting cast (### A.) + volume-scoped cast isolation
        vc_root = tmp / "vol_char_book"
        (vc_root / "01-macro").mkdir(parents=True)
        (vc_root / "02-meso").mkdir(parents=True)
        vc_v1 = vc_root / "03-micro" / "chapters" / "vol01"
        vc_v2 = vc_root / "03-micro" / "chapters" / "vol02"
        vc_v1.mkdir(parents=True)
        vc_v2.mkdir(parents=True)
        (vc_root / "01-macro" / "characters.md").write_text(
            "## 一、全书核心角色\n\n### 1. 陆云川（主角）\n- **外在锚点**：旧皮箱\n\n"
            "## 二、重要配角卡（活跃期 · 跨卷或独占多章）\n\n"
            "### A. 秦明远（重要配角 / vol01–vol02）\n- **外在锚点与职业滤镜**：掌柜算盘\n",
            encoding="utf-8",
        )
        (vc_root / "02-meso" / "vol01-beats.md").write_text(
            "# 第一卷细纲：风起\n\n"
            "## 2. 本卷限定配角速写卡（仅活在本卷，不写入 01-macro）\n\n"
            "- **沈知秋**（本卷限定配角 / 第 1–4 章）：\n"
            "  - **锚点与职业滤镜**：旧账本\n"
            "  - **独立小算盘**：补上亏空\n"
            "  - **单点反差与底线**：客气 ↔ 护短\n"
            "  - **本卷三拍微弧**：戒备 → 搭手 → 离开\n",
            encoding="utf-8",
        )
        for idx in range(1, 5):
            (vc_v1 / f"ch00{idx}.md").write_text(
                f"# 第{idx}章 查账\n\n"
                "沈知秋捏紧袖口，翻开账册。\n\n"
                "秦明远也跟着捏紧袖口，盯着铜锁没动。\n\n"
                + ("沈知丘抬头看了一眼门外。\n\n" if idx == 4 else ""),
                encoding="utf-8",
            )
        (vc_v2 / "ch005.md").write_text(
            "# 第5章 远行\n\n秦明远和陆云川商量行程，路过沈知丘旧铺。\n",
            encoding="utf-8",
        )
        r = run_py("style_lint.py", ["--chapter", str(vc_v1 / "ch004.md"), "--json"])
        if r.returncode != 0:
            return False, f"style_lint.py vol01 cast test failed: {r.stderr}"
        vc1_res = json.loads(r.stdout)
        if vc1_res["characters_loaded"] != 3:
            return False, f"Expected 3 chars loaded in vol01 (core + A. supporting + vol-scoped), got {vc1_res['characters_loaded']}"
        if not any("沈知丘" in w and "沈知秋" in w for w in vc1_res["name_typo_warnings"]):
            return False, f"Volume-scoped character typo not caught: {vc1_res['name_typo_warnings']}"
        if not any(f.get("focus") == "actor" and f.get("actor_hits", 0) > 0 and "袖口" in f.get("phrase", "") for f in vc1_res["cross_chapter_fatigue"]):
            return False, f"Volume-scoped actor proximity fatigue failed: {vc1_res['cross_chapter_fatigue']}"

        r = run_py("style_lint.py", ["--chapter", str(vc_v2 / "ch005.md"), "--json"])
        if r.returncode != 0:
            return False, f"style_lint.py vol02 isolation test failed: {r.stderr}"
        vc2_res = json.loads(r.stdout)
        if vc2_res["characters_loaded"] != 2:
            return False, f"Expected 2 chars loaded in vol02 (no vol01 cast leak), got {vc2_res['characters_loaded']}"
        if any("沈知秋" in w for w in vc2_res["name_typo_warnings"]):
            return False, f"vol01 cast leaked into vol02 typo radar: {vc2_res['name_typo_warnings']}"

        # 3. export_book.py (--list-templates, 3-layer txt, legacy flat txt, PDF AUTHOR_REQUIRED)
        r = run_py("export_book.py", ["--list-templates"])
        if r.returncode != 0 or "classic-book" not in r.stdout:
            return False, f"export_book.py --list-templates failed: {r.stderr}"

        out_txt = tmp / "book3l.txt"
        r = run_py("export_book.py", ["--book-dir", str(book_3l), "--output", str(out_txt)])
        if r.returncode != 0 or "Chapters: 2" not in r.stdout or not out_txt.is_file():
            return False, f"export_book.py 3-layer txt failed: rc={r.returncode} out={r.stdout} err={r.stderr}"

        legacy_book = tmp / "legacy_book"
        (legacy_book / "chapters").mkdir(parents=True)
        (legacy_book / "00-bible.md").write_text("# 《旧工程测试》\n", encoding="utf-8")
        (legacy_book / "chapters" / "ch001.md").write_text("# 第一章 旧版\n\n正文内容。\n", encoding="utf-8")
        out_leg_txt = tmp / "legacy.txt"
        r = run_py("export_book.py", ["--book-dir", str(legacy_book), "--output", str(out_leg_txt)])
        if r.returncode != 0 or "Chapters: 1" not in r.stdout:
            return False, f"export_book.py legacy flat failed: {r.stdout} {r.stderr}"

        # PDF missing author config should exit 2 with AUTHOR_REQUIRED
        r = run_py(
            "export_book.py",
            [
                "--book-dir",
                str(book_3l),
                "--format",
                "pdf",
                "--author-config",
                str(tmp / "nonexistent_local.json"),
                "--output",
                str(tmp / "test.pdf"),
            ],
        )
        if r.returncode != 2 or "AUTHOR_REQUIRED" not in (r.stderr + r.stdout):
            return False, f"export_book.py AUTHOR_REQUIRED check failed: rc={r.returncode} err={r.stderr}"

        # 4. scan_knowledge.py (baseline + diff)
        k_corpus = tmp / "k_corpus.txt"
        k_corpus.write_text("饕餮 饕餮 饕餮 狻猊 狻猊 九婴 九婴", encoding="utf-8")
        k_dir = tmp / "knowledge"
        k_dir.mkdir()
        (k_dir / "02-beasts-lore.md").write_text("## 饕餮 [已联网考据]\n", encoding="utf-8")
        r = run_py(
            "scan_knowledge.py",
            ["--corpus", str(k_corpus), "--knowledge-dir", str(k_dir), "--new-only", "--min-count", "2", "--json"],
        )
        if r.returncode != 0:
            return False, f"scan_knowledge.py failed: {r.stderr}"
        k_res = json.loads(r.stdout)
        all_new = {t["term"] for c in k_res["categories"] for t in c.get("new_terms", [])}
        all_existing = {t["term"] for c in k_res["categories"] for t in c.get("existing_terms", [])}
        if "饕餮" not in all_existing or "狻猊" not in all_new or "九婴" not in all_new:
            return False, f"scan_knowledge.py diff mismatch: new={all_new} existing={all_existing}"

        # 5. prepare_blind_pack.py (strips frontmatter & HTML comments, persona prompts, >5 ch warning)
        bp_book = tmp / "bp_book"
        bp_v1 = bp_book / "03-micro" / "chapters" / "vol01"
        bp_v1.mkdir(parents=True)
        for idx in range(1, 7):
            (bp_v1 / f"ch00{idx}.md").write_text(
                f"---\nchapter: {idx}\npov: SECRET_POV_{idx}\nvolume: 第一卷\n---\n\n"
                f"# 第{idx}章 标题{idx}\n\n"
                f"<!-- SECRET_NOTE_{idx} 伏笔F-999 -->\n\n"
                f"这是第{idx}章的正文内容。\n",
                encoding="utf-8",
            )
        bp_out = tmp / "blind_pack.md"
        bp_readers = bp_book / "reader"
        bp_readers.mkdir(parents=True)
        for pkey in ("pacing", "logic", "craft"):
            (bp_readers / f"{pkey}.md").write_text(
                f"# 读者记忆 {pkey}\n\n"
                "- **最后永久提交章节**：`ch001`\n"
                "- **暂存覆盖范围**：`ch002–ch003`\n\n"
                "## 一、永久记忆区\n\n"
                "### 1.3 近景清晰\n"
                f"- PERM_MEM_{pkey.upper()}_CH001\n\n"
                "## 二、暂存记忆区\n\n"
                "### [ch001]\n"
                f"- STAGED_{pkey.upper()}_CH001\n\n"
                "### [ch002]\n"
                f"- STAGED_{pkey.upper()}_CH002\n\n"
                "### [ch003]\n"
                f"- STAGED_{pkey.upper()}_CH003\n",
                encoding="utf-8",
            )
        r = run_py(
            "prepare_blind_pack.py",
            ["--book-dir", str(bp_book), "--chapters", "2-3", "--personas", "all", "--mode", "combined", "--output", str(bp_out), "--json"],
        )
        if r.returncode != 0 or not bp_out.is_file():
            return False, f"prepare_blind_pack.py combined failed: rc={r.returncode} stderr={r.stderr}"
        bp_res = json.loads(r.stdout)
        bp_txt = bp_out.read_text(encoding="utf-8")
        if "SECRET_POV" in bp_txt or "SECRET_NOTE" in bp_txt or "F-999" in bp_txt:
            return False, "prepare_blind_pack.py failed to strip frontmatter or HTML comments"
        comb_prompt = bp_res.get("combined_prompt", "")
        if "PERM_MEM_PACING_CH001" not in comb_prompt or "STAGED_PACING_CH001" not in comb_prompt:
            return False, "prepare_blind_pack.py failed to load prior reader memory"
        if "STAGED_PACING_CH002" in comb_prompt or "STAGED_LOGIC_CH003" in comb_prompt:
            return False, "prepare_blind_pack.py leaked current/future staged memory into combined prompt"

        # Parallel mode + ch1 bridge warning
        r_par = run_py(
            "prepare_blind_pack.py",
            ["--book-dir", str(bp_book), "--chapters", "1-3", "--personas", "all", "--mode", "parallel", "--bridge", "测试桥接", "--output", str(bp_out), "--json"],
        )
        if r_par.returncode != 0:
            return False, f"prepare_blind_pack.py parallel failed: {r_par.stderr}"
        par_res = json.loads(r_par.stdout)
        if par_res["chapter_count"] != 3 or set(par_res["subagent_prompts"].keys()) != {"pacing", "logic", "craft"}:
            return False, f"prepare_blind_pack.py unexpected metadata: {par_res}"
        if not any("chapter 1" in w.lower() for w in par_res.get("warnings", [])):
            return False, f"prepare_blind_pack.py did not warn on ch1 with --bridge: {par_res['warnings']}"

        # --prune-staged-from 2 keeps ch001 & permanent section, removes ch002 & ch003
        r_prune = run_py("prepare_blind_pack.py", ["--book-dir", str(bp_book), "--prune-staged-from", "2", "--json"])
        if r_prune.returncode != 0:
            return False, f"prepare_blind_pack.py prune failed: {r_prune.stderr}"
        pacing_after = (bp_readers / "pacing.md").read_text(encoding="utf-8")
        if "PERM_MEM_PACING_CH001" not in pacing_after or "STAGED_PACING_CH001" not in pacing_after:
            return False, "prepare_blind_pack.py prune dropped permanent or kept staged ch001 memory"
        if "STAGED_PACING_CH002" in pacing_after or "STAGED_PACING_CH003" in pacing_after:
            return False, "prepare_blind_pack.py prune failed to remove ch002/ch003 staged entries"

        r_big = run_py("prepare_blind_pack.py", ["--book-dir", str(bp_book), "--chapters", "1-6", "--json"])
        if r_big.returncode != 0 or not any(">5" in w for w in json.loads(r_big.stdout).get("warnings", [])):
            return False, "prepare_blind_pack.py did not warn when >5 chapters selected"

        # 6. prepare_sandbox.py (strips far-future spoilers + multi-actor physical isolation + beats + limited cast)
        sb_book = tmp / "sb_book"
        (sb_book / "01-macro").mkdir(parents=True)
        (sb_book / "02-meso").mkdir(parents=True)
        (sb_book / "01-macro" / "characters.md").write_text(
            "## 一、全书核心角色\n\n"
            "### 1. 陆云川（主角）\n"
            "- **外在锚点**：实际寿龄逾三百载，骨相停在青年模样；穿灰布长衫，拎旧皮箱（箱底乃残锋重锻，本人尚不知情）。\n"
            "- **核心欲望**：查清假账\n"
            "- **当前动态状态**：\n"
            "  - **所在位置**：LATE_BOOK_STATE_CH100\n"
            "- **远期隐藏真相（宏观/中观私有 · 微观起草禁读）**：ULTIMATE_SECRET_ENDGAME\n\n"
            "### A. 秦明远（重要配角 / vol01–vol02）\n"
            "- **外在锚点与职业滤镜**：掌柜算盘\n"
            "- **核心执念与自洽逻辑**：秘密底牌QMY_PRIVATE\n\n"
            "## 四、分卷关系温度与称呼演进表（远期剧透区 · 微观起草仅读当前卷列）\n"
            "| 陆云川 × 秦明远 | 卷1互疑 | 卷2决裂FUTURE_SPOILER |\n",
            encoding="utf-8",
        )
        (sb_book / "02-meso" / "vol01-beats.md").write_text(
            "# 第一卷细纲\n\n"
            "## 2. 本卷限定配角速写卡\n"
            "- **沈知秋**（本卷限定配角 / 第 1–4 章）：\n"
            "  - **锚点与职业滤镜**：旧账本\n"
            "  - **独立小算盘**：补上亏空SZQ_PRIVATE\n\n"
            "## 3. 逐章细纲\n\n"
            "### 第 2 章：《茶席对质》\n"
            "- **POV 与时空**：陆云川；雨夜茶棚\n"
            "- **在场人物**：陆云川、秦明远、沈知秋\n"
            "- **本章核心任务 & 冲突**：试探账册去向 `[空间动线：门外 → 跨槛 → 案前]`\n",
            encoding="utf-8",
        )
        (sb_book / "02-meso" / "timeline-state.md").write_text(
            "## 4. 角色物理状态与信息差防火墙\n\n"
            "| 角色名 | 当前精确位置 | 伤势 / 体力 | 已掌握关键情报 | 明确尚不知道的情报（信息防火墙） | 更新章节 |\n"
            "| :--- | :--- | :--- | :--- | :--- | :--- |\n"
            "| 陆云川 | 茶棚 | 完好 | FW_KNOWN_LYC | FW_UNKNOWN_LYC | ch001 |\n"
            "| 秦明远 | 茶棚 | 完好 | FW_KNOWN_QMY | FW_UNKNOWN_QMY | ch001 |\n",
            encoding="utf-8",
        )
        sb_out = tmp / "sandbox_multi"
        r = run_py(
            "prepare_sandbox.py",
            [
                "--book-dir", str(sb_book),
                "--chapter", "2",
                "--chars", "陆云川,秦明远,沈知秋",
                "--mode", "multi",
                "--output-dir", str(sb_out),
                "--json",
            ],
        )
        if r.returncode != 0:
            return False, f"prepare_sandbox.py failed: rc={r.returncode} stderr={r.stderr}"
        sb_res = json.loads(r.stdout)
        if sb_res["missing_characters"] or sb_res["chapter_context"].get("title") != "《茶席对质》":
            return False, f"prepare_sandbox.py missing chars or chapter context: {sb_res['missing_characters']} / {sb_res['chapter_context']}"
        a1 = (sb_out / "actor_01_陆云川.md").read_text(encoding="utf-8")
        a2 = (sb_out / "actor_02_秦明远.md").read_text(encoding="utf-8")
        a3 = (sb_out / "actor_03_沈知秋.md").read_text(encoding="utf-8")
        if "ULTIMATE_SECRET_ENDGAME" in a1 or "FUTURE_SPOILER" in a1:
            return False, "prepare_sandbox.py leaked far-future spoilers into actor prompt"
        if "FW_KNOWN_LYC" not in a1 or "FW_KNOWN_QMY" in a1 or "QMY_PRIVATE" in a1 or "SZQ_PRIVATE" in a1:
            return False, "prepare_sandbox.py failed per-actor isolation for actor_01"
        if "QMY_PRIVATE" not in a2 or "FW_KNOWN_QMY" not in a2 or "FW_KNOWN_LYC" in a2 or "SZQ_PRIVATE" in a2:
            return False, "prepare_sandbox.py failed per-actor isolation for actor_02"
        if "本人尚不知情" in a2 or "实际寿龄" in a2 or "残锋重锻" in a2:
            return False, f"prepare_sandbox.py leaked backstage spoilers via public_anchor into actor_02: {a2}"
        if "SZQ_PRIVATE" not in a3 or "QMY_PRIVATE" in a3 or "FW_KNOWN_LYC" in a3:
            return False, "prepare_sandbox.py failed per-actor isolation for actor_03 (volume-limited cast)"

        # Verify --state-file & --arc-name cross-chapter resumption + --static-only
        state_file = tmp / "sandbox-state.md"
        state_file.write_text("SNAPSHOT_TOKEN_PRIOR_ROUND: 甲方已起疑心。\n", encoding="utf-8")
        r_st = run_py(
            "prepare_sandbox.py",
            [
                "--book-dir", str(sb_book),
                "--arc-name", "跨两章对质弧",
                "--state-file", str(state_file),
                "--chars", "陆云川,秦明远",
                "--mode", "multi",
                "--static-only",
                "--json",
            ],
        )
        if r_st.returncode != 0:
            return False, f"prepare_sandbox.py --static-only/--state-file failed: {r_st.stderr}"
        st_res = json.loads(r_st.stdout)
        st_a1 = st_res["actor_prompts"]["陆云川"]
        if not st_res.get("static_only") or "LATE_BOOK_STATE_CH100" in st_a1 or "FW_KNOWN_LYC" in st_a1:
            return False, "prepare_sandbox.py --static-only leaked dynamic state or firewall"
        if "SNAPSHOT_TOKEN_PRIOR_ROUND" not in st_a1 or "SNAPSHOT_TOKEN_PRIOR_ROUND" not in st_res["director_brief"]:
            return False, "prepare_sandbox.py --state-file snapshot missing from actor or director brief"
        if "跨两章对质弧" not in st_res["director_brief"]:
            return False, "prepare_sandbox.py --arc-name missing from director brief"
        if "查清假账" not in st_a1 or "旧皮箱" not in st_a1:
            return False, "prepare_sandbox.py --static-only dropped static persona fields"

    return True, "All 6 scripts passed end-to-end regression tests (including blind-pack, sandbox isolation & legacy compatibility)"


def main() -> int:
    checks = [
        ("1. Python scripts compile & no .ps1 leftovers", check_scripts),
        ("2. JSON syntax & schema validation", check_jsons),
        ("3. Markdown relative link integrity", check_markdown_links),
        ("4. Active doc stale path scan", check_stale_refs),
        ("5. End-to-end functional & regression suite", check_end_to_end),
    ]
    failed = 0
    print(f"=== ink-loom Skill Verification ({REPO_ROOT}) ===")
    for label, fn in checks:
        ok, msg = fn()
        status = "PASS" if ok else "FAIL"
        print(f"[{status}] {label}: {msg}")
        if not ok:
            failed += 1
    if failed:
        print(f"\nVERDICT: FAIL ({failed}/{len(checks)} checks failed)")
        return 1
    print(f"\nVERDICT: ALL PASS ({len(checks)}/{len(checks)} checks passed)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
