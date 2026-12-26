#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Quantitative style, AI-cliche, punctuation, typo, repetition & timeline linter for novel chapters.

Zero third-party dependencies (Python 3.9+ standard library only).
Cross-platform (Windows / macOS / Linux):
  - Checks metrics against 03-micro/metrics.json (or legacy metrics.json).
  - Merges built-in ai_cliches.json with optional local ink-loom.cliches.local.json.
  - Checks structural monotony (repeated openers, uniform sentence streaks, nested 'de' stacks).
  - Enhanced 0-token static checks (100% genre-agnostic, zero single-book wordlists):
      1. Punctuation balance, half-width leakage, unanchored dialogue runs, and scene-divider (`---`) double-blank-line spacing.
      2. Character name near-miss typo / confusion radar (auto-reads 01-macro/characters.md).
      3. Sliding-window local repetition radar (500-char window, 2-4 char CJK n-grams).
      4. Timeline & distance anchor pre-check (auto-cross-checks 02-meso/timeline-state.md).
      5. Pure dynamic cross-chapter fatigue radar (auto-scans previous N chapters in same folder).
      6. Generic Chinese dialogue emotion-tag ratio check (grammar-level, cross-genre).
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

DIALOGUE_RE = re.compile(r"“[^”\r\n]*”|「[^」\r\n]*」|『[^』\r\n]*』|\"[^\"\r\n]+\"")
SENTENCE_SPLIT_RE = re.compile(r"[。！？!?]+[”」』’\)）]*")
SENTENCE_STRIP_RE = re.compile(r"[\s\"“”「」『』。，,；;：:、（）()]+")
CLAUSE_SPLIT_RE = re.compile(r"[。，！？；：、!?,;:“”「」『』\"]+")
SCENE_BREAK_RE = re.compile(r"^([-*_]\s*){3,}$")
HEADING_NUM = r"[0-9０-９零〇一二三四五六七八九十百千万两壹贰叁肆伍陆柒捌玖拾]+"
CHAPTER_HEADING_RE = re.compile(
    rf"^(?:={{2,}}\s*|☆、\s*)?"
    rf"(?:第{HEADING_NUM}"
    rf"(?:章(?:$|[\s　:：、\-—\.·|]|[^。，；]{{1,20}}$)|[节卷回集幕](?:$|[\s　:：、\-—\.·|]))"
    rf"|Chapter\s+\d+(?:\b|$)"
    rf"|(?:楔子|序章|序幕|终章|尾声|番外)(?:$|[\s　:：、\-—]))"
)

CJK_RUN_RE = re.compile(r"[\u4e00-\u9fff]+")

# Characters unlikely to start/replace inside a near-miss 3-char personal name typo
TYPO_COMMON_EDGE_CHARS = set(
    "的了是在不有和说看笑走来去起出进上下左右前后里外中个这那他她它你我咱们之乎者也"
    "便就却还又也都只才要能会可被把让叫给向对从到于与及或而但因为所以如果虽然已经正"
    "没无非很太更最真挺将得着过地得啊呀呢吧嘛哦嗯哎哼切哈呵哇"
    "抬低点头转身站坐跑站伸收按拉推拍敲抓握持抱拿放开合开关"
    "道问叫喊答叹皱睁闭扫瞪盯瞥望瞧听闻想念觉知懂明白怕"
    "一二三四五六七八九十百千万两半几每各全整单双"
    "身手脚眼眉口嘴脸面鼻耳发胸背腹肩腕指掌腰腿膝"
    "声气色光影风雪雨火水烟灰尘土石木铁铜银金玉纸书剑刀枪"
    "门窗墙桌椅案床屋室堂院阶巷街路桥亭台阁楼山河江海天夜晨昏日"
)
# Common second/middle words that make false-positive matches with a character name
TYPO_COMMON_BIGRAMS = {
    "没有", "不是", "可以", "已经", "如果", "虽然", "但是", "所以", "因为", "而且", "还是", "或者",
    "不过", "只是", "却是", "也是", "都是", "就是", "便是", "不会", "不能", "不知", "不管", "不要",
    "一样", "一直", "一下", "一点", "一阵", "一声", "一道", "一口", "一片", "一只", "一个", "一把",
    "什么", "怎么", "为什么", "多少", "那么", "这么", "这里", "那里", "此时", "此刻", "这时", "那时",
    "自己", "别人", "他人", "众人", "所有人", "两人", "二人", "三人", "几人", "有人", "无人",
    "抬头", "低头", "点头", "摇头", "转身", "回身", "起身", "伸手", "抬手", "挥手", "摆手", "按住",
    "开口", "闭口", "冷笑", "轻笑", "微笑", "笑了", "说道", "问道", "答道", "喝道", "低声", "沉声",
    "脸色", "神色", "目光", "视线", "声音", "气息", "动作", "身影", "脚步", "眉头", "眼角", "嘴角",
    "心中", "心里", "心头", "手里", "手中", "袖里", "袖中", "门外", "门内", "屋外", "屋内", "院里",
    "空中", "地上", "桌上", "案上", "窗外", "窗前", "身后", "身前", "身旁", "面前", "眼前",
    "起来", "下来", "出来", "进来", "过来", "过去", "回去", "上去", "下去", "出去", "进去",
    "看着", "盯着", "望着", "瞧着", "听着", "说着", "笑着", "握着", "抓着", "按着", "拿着", "抱着",
    "看见", "听见", "发现", "感觉", "觉得", "似乎", "仿佛", "好像", "仿佛", "依然", "依旧", "终于",
    "突然", "忽然", "渐渐", "慢慢", "缓缓", "轻轻", "微微", "静静", "冷冷", "淡淡", "深深", "紧紧",
    "死死", "稳稳", "狠狠", "轻轻地", "缓缓地", "慢慢地", "忽然间", "突然间", "刹那间",
    "之后", "之前", "之间", "之上", "之下", "之中", "之内", "之外", "以前", "以后", "以后",
    "今日", "今夜", "昨夜", "昨日", "明日", "明夜", "当年", "当初", "此时", "片刻", "半晌", "良久",
    "时候", "时间", "地方", "东西", "事情", "样子", "模样", "意思", "话音", "话语", "问题", "办法",
    "大人", "先生", "师父", "长老", "公子", "少主", "姑娘", "前辈", "弟子", "守阁", "巡使", "执事",
}

# Stopwords for sliding-window local repetition radar (neutral grammar/body/scene nouns)
REP_STOPWORDS_CHARS = set("的了是在不有和就都而及与着或一二三四五六七八九十百千万两这那之乎者也")
REP_STOPWORDS = TYPO_COMMON_BIGRAMS | {
    "这一", "那一", "这个", "那个", "这些", "那些", "他们", "她们", "它们", "我们", "你们", "咱们",
    "没有", "并没有", "还没", "尚未", "再也", "也不", "都不", "却不", "并不", "还不", "就不", "也不曾",
    "一眼", "一步", "一声", "一寸", "一尺", "一丈", "一息", "一缕", "一抹", "一丝", "一股", "一场",
    "一片", "一阵", "一层", "一道", "一口", "一根", "一条", "一只", "一枚", "一张", "一本", "一柄",
    "半步", "半寸", "半息", "半天", "半响", "半张", "半截", "半个", "几分", "几步", "几息", "几人",
    "个人", "人们", "地方", "那里", "这里", "哪儿", "这儿", "那儿", "里面", "外面", "上面", "下面",
    "前面", "后面", "旁边", "中间", "左右", "前后", "上下", "内外", "里外", "角落", "边缘", "远处",
    "底下", "头上", "脚底", "顶上", "桌上", "台上", "台下", "台心", "桥头", "坡上", "坡下", "山上", "山下",
    "东侧", "西侧", "南侧", "北侧", "左侧", "右侧", "东面", "西面", "南面", "北面", "东头", "西头", "南头", "北头",
    "门边", "窗边", "墙边", "桌边", "床边", "岸边", "河边", "路边", "街边", "身侧", "身边", "手边",
    "手里", "手上", "手中", "脚下", "脚边", "身上", "身侧", "身边", "耳边", "耳畔", "眼底", "眼中",
    "眼里", "眉心", "眉梢", "眉眼", "鼻息", "唇边", "指尖", "指节", "掌心", "虎口", "手腕", "胳膊",
    "肩头", "胸口", "后背", "腰间", "袖口", "袖底", "衣袖", "衣襟", "裙摆", "下摆", "衣角",
    "起来", "下来", "出来", "进来", "过来", "过去", "回去", "上去", "下去", "回来", "进去", "出去",
    "开了", "走了", "笑了", "看了", "说了", "问了", "停了", "落了", "断了", "沉了", "亮了", "暗了",
    "冷了", "凉了", "静了", "响了", "住了", "死了", "来了", "去了", "到了", "过了", "成了",
    "他的", "她的", "它的", "我的", "你的", "人的", "里的", "上的", "下的", "中的", "外的", "内的",
    "来的", "去的", "说的", "看的", "做的", "拿的", "走的", "生的", "死的", "旧的", "新的", "好的",
    "一下", "一点", "一番", "一遍", "一回", "一次", "一顿", "一抖", "一震", "一晃", "一闪", "一沉",
    "一愣", "一紧", "一松", "一偏", "一侧", "一转", "一扬", "一垂", "一挑", "一按", "一抓", "一扣",
    "一抽", "一拍", "一推", "一拉", "一掠", "一踏", "一跃", "一落", "一停", "一收", "一挥", "一劈",
    "一剑", "一刀", "一拳", "一掌", "一脚", "一击", "一招", "一式", "一点儿",
    "像是", "像个", "仿佛", "犹如", "宛如", "如同", "似乎", "好像", "一样", "一般",
    "已经", "刚刚", "方才", "刚才", "刚才", "随即", "立刻", "立即", "顿时", "猛然", "骤然", "陡然",
    "忽然", "突然", "慢慢", "缓缓", "轻轻", "微微", "静静", "默默", "渐渐", "暗暗", "悄悄", "稳稳",
    "紧紧", "死死", "冷冷", "淡淡", "深深", "狠狠", "重重", "久久", "隐隐", "约莫", "大约", "大概",
    "甚至", "竟然", "居然", "果然", "显然", "明明", "偏偏", "恰恰", "恰好", "刚好", "正好", "只见",
    "若是", "如果", "只要", "只有", "无论", "不管", "即使", "哪怕", "虽然", "尽管", "因为", "所以",
    "因此", "于是", "然而", "可是", "但是", "不过", "只是", "却是", "而且", "并且", "或者", "还是",
    "什么", "怎么", "为何", "哪里", "谁也", "谁都", "不知", "不知道", "不曾", "未曾", "并未",
    "声音", "气息", "味道", "温度", "光线", "火光", "月光", "日光", "天光", "天色", "雨水", "雨水",
    "雨水", "风声", "雨声", "脚步", "脚步声", "呼吸", "心跳", "血迹", "鲜血", "碎霜", "寒气", "雾气",
    "空气", "灰尘", "碎屑", "桌面", "桌上", "椅子", "茶碗", "碗沿", "茶汤", "茶水", "苦茶", "炉火",
    "炭火", "蜡烛", "火把", "灯笼", "油灯", "风灯", "烛火", "火星", "门框", "门槛", "木门", "石阶",
    "台阶", "院子", "墙根", "墙头", "屋檐", "瓦片", "屋顶", "青石", "泥水", "湿泥", "石板",
    "看着", "盯着", "望着", "扫过", "落在", "停在", "压在", "按在", "搭在", "悬在", "贴在", "靠在",
    "站在", "坐在", "蹲在", "跪在", "躺在", "走在", "躲在", "藏在", "缩在", "挂在", "别在", "揣在",
    "说着", "问道", "答道", "开口", "闭眼", "抬头", "低头", "点头", "摇头", "转身", "回身", "起身",
    "伸手", "抬手", "探手", "缩手", "收手", "垂手", "背手", "挥手", "摆手", "甩开", "扯住", "拽住",
    "声音低", "语气平", "脸色微", "眼神微", "目光落", "心里一", "心头一",
    "说话", "开口说", "淡淡道", "冷冷道", "低声道", "沉声道", "轻声道", "笑着说", "慢条斯",
    "忍不住", "来不及", "没来得", "说不上", "算不上", "管不了", "顾不上", "受不了", "想不到", "看不出",
    "听不出", "分不清", "说不清", "看不清", "听不清", "记不清", "看得到", "听得到", "做得到",
    "所有人", "大多数", "一大半", "这一刻", "那一刻", "这一瞬", "那一瞬", "下一刻", "下一瞬",
    "一句话", "半句话", "一个字", "半个字", "两句话", "三句话",
    "的时候", "的模样", "的样子", "的声音", "的气息", "的目光", "的眼神", "的手指", "的脸色",
    "的手腕", "的袖口", "的肩头", "的背影", "的身影", "的脚步", "的动作", "的味道",
    "在原地", "在手里", "在手中", "在桌上", "在门外", "在门内", "在地上", "在空气", "在心头",
    "朝他", "朝她", "向他", "向她", "对他说", "对她说", "看他", "看她", "盯着他", "盯着她",
}

# Timeline / distance extraction patterns
DATE_RE = re.compile(r"(?:正|一|二|三|四|五|六|七|八|九|十|十一|十二|冬|腊)月(?:初[一二三四五六七八九十]|十[一二三四五六七八九]|廿[一二三四五六七八九]|二十[一二三四五六七八九]?|三十|[0-9]{1,2}日?)")
SHICHEN_RE = re.compile(r"(?:[子丑寅卯辰巳午未申酉戌亥]时(?:初刻?|正刻?|末刻?|三刻|一刻)?|[一二三四五]更(?:初|天|鼓|末|半)?|半个时辰|[一二三四五六七八九十两半0-9]+个?时辰)")
COUNTDOWN_RE = re.compile(r"(?:剩|余|还有|距[^，。；]{1,10}(?:剩|余|还有|仅余|只剩|尚余))\s*[0-9一二三四五六七八九十两半]+\s*[日天夜]")
DISTANCE_RE = re.compile(r"[0-9一二三四五六七八九十百千万两几半]+(?:余|来)?[里丈尺步]")

HALF_WIDTH_PUNCT_RE = re.compile(r"[\u4e00-\u9fff][,?!;:]|[,?!;:][\u4e00-\u9fff]|[\u4e00-\u9fff]\.(?![\.\d])")

# Genre-agnostic Chinese dialogue emotion-tag grammar patterns (works for ancient & modern fiction alike)
DIALOGUE_EMOTION_TAG_RE = re.compile(
    r"(?:"
    r"(?:冷冷|淡淡|轻轻|低低|沉沉|平静|冷漠|温和|冷硬|冰冷|沙哑|无奈|讽刺|嘲弄|嗤笑|冷笑|轻笑|淡笑|木然|面无表情)地?\s*(?:说|道|问|答|喝|叹|笑|开口|回|接|补|喊|叫|嘀咕|呢喃|反问|追问|低语|应)"
    r"|(?:冷|淡|轻|低|沉|柔|平|闷|寒)声(?:说|道|问|答|喝|叹|回|接|反问|追问|开口|应)?"
    r"|(?:声音|语气|嗓音)(?:极|很|颇|略|微|稍|竟|却|仍|依旧|异常|十分|格外)?(?:冰冷|冷硬|冷淡|冷冽|冷漠|低沉|沙哑|平淡|平静|轻柔|微颤|发颤|僵硬|轻飘|发冷|发沉|温和|淡漠|急促|干涩|阴沉|发抖|柔和)"
    r")"
)


def read_utf8(file_path: Path) -> str:
    return file_path.read_text(encoding="utf-8-sig")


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
    return round(sorted_values[lo] + (sorted_values[hi] - sorted_values[lo]) * (idx - lo), 2)


def is_chapter_heading(line: str) -> bool:
    trimmed = line.strip()
    if not trimmed or len(trimmed) > 45:
        return False
    if re.match(r"^#+\s+", trimmed):
        return True
    if any(ch in trimmed for ch in "。，；"):
        return False
    return bool(CHAPTER_HEADING_RE.match(trimmed))


def strip_inline_markdown(line: str) -> str:
    s = re.sub(r"^\s*(?:>\s*)+", "", line)
    s = re.sub(r"~~(.+?)~~", r"\1", s)
    s = re.sub(r"\*\*(.+?)\*\*", r"\1", s)
    s = re.sub(r"\*(.+?)\*", r"\1", s)
    s = re.sub(r"__(.+?)__", r"\1", s)
    s = re.sub(r"(?<![A-Za-z0-9_])_(.+?)_(?![A-Za-z0-9_])", r"\1", s)
    return s.strip()


def infer_book_dir(chapter_path: Path, explicit_book_dir: str) -> Optional[Path]:
    if explicit_book_dir:
        p = Path(explicit_book_dir).resolve()
        return p if p.is_dir() else None
    # Auto-infer from <book>/03-micro/chapters/volNN/chNNN.md or <book>/chapters/...
    for parent in chapter_path.parents:
        if (parent / "01-macro").is_dir() or (parent / "02-meso").is_dir():
            return parent
        if (parent / "00-bible.md").is_file() or (parent / "01-characters.md").is_file() or (parent / "05-timeline-state.md").is_file():
            return parent
    return None


def find_book_file(book_dir: Optional[Path], *candidates: str) -> Optional[Path]:
    if book_dir is None:
        return None
    for rel in candidates:
        p = book_dir / rel
        if p.is_file():
            return p
    return None


def _add_clean_name(target: Set[str], raw: str) -> None:
    for part in re.split(r"[/、,，\s]+", raw.strip()):
        cleaned = re.sub(r"（.*?）|\(.*?\)|[*`「」『』《》]", "", part).strip()
        if re.fullmatch(r"[\u4e00-\u9fff]{2,4}", cleaned):
            target.add(cleaned)


CHARACTER_GENERICS = {
    "核心角色", "重要配角", "活跃配角", "次要角色", "限定配角", "归档角色",
    "主角", "配角", "角色名", "配角名", "姓名", "身份", "备注",
}


def find_volume_beats_file(book_dir: Optional[Path], chapter_path: Path) -> Optional[Path]:
    """Locate the current volume's 02-meso/volNN-beats.md (or legacy 02-outline.md)."""
    if book_dir is None:
        return None
    vol_name = chapter_path.parent.name
    beats_candidates: List[str] = []
    if re.match(r"^vol\d+", vol_name, re.IGNORECASE):
        beats_candidates.append(f"02-meso/{vol_name.lower()}-beats.md")
    beats_candidates.append("02-outline.md")
    return find_book_file(book_dir, *beats_candidates)


def _extract_names_from_text(text: str, allow_top_bullets: bool = False) -> Set[str]:
    names: Set[str] = set()
    # Headings: ### 1. 林青舟（主角 / 旧名：沈长河） | ### A. 秦明远（重要配角） | ### 角色名
    for m in re.finditer(r"(?m)^###\s+(?:[A-Za-z0-9]+\.\s*)?([^\r\n]+)", text):
        header = m.group(1)
        main = re.split(r"[（(]", header, maxsplit=1)[0]
        _add_clean_name(names, main)
        for alias_m in re.finditer(r"(?:旧名|本名|化名|又名)[：:\s]*([\u4e00-\u9fff]{2,4})", header):
            names.add(alias_m.group(1))
    # Table rows: | **老陈** | ...
    for m in re.finditer(r"(?m)^\|\s*\*\*([^*\r\n]+)\*\*\s*\|", text):
        cell = m.group(1)
        _add_clean_name(names, cell)
        for pm in re.finditer(r"[（(](?:旧名|本名|化名|又名)[：:\s]*([\u4e00-\u9fff]{2,4})[）)]", cell):
            names.add(pm.group(1))
    # Top-level (unindented) bullets used in volNN-beats.md limited-supporting-cast cards:
    # - **沈知秋**（本卷限定配角 / 第 1–4 章）：
    if allow_top_bullets:
        for m in re.finditer(r"(?m)^-\s+\*\*([^*\r\n]+)\*\*([^\r\n]*)", text):
            raw_name, tail = m.group(1), m.group(2)
            if re.match(r"^\s*[：:]", tail):
                continue
            _add_clean_name(names, raw_name)
            for pm in re.finditer(r"[（(](?:旧名|本名|化名|又名)[：:\s]*([\u4e00-\u9fff]{2,4})[）)]", tail):
                names.add(pm.group(1))
    return {n for n in names if n not in CHARACTER_GENERICS}


def extract_character_names(characters_md: Optional[Path]) -> Set[str]:
    if characters_md is None:
        return set()
    return _extract_names_from_text(read_utf8(characters_md), allow_top_bullets=False)


def extract_volume_character_names(beats_md: Optional[Path]) -> Set[str]:
    """Extract volume-scoped supporting character names from `volNN-beats.md` limited-cast section."""
    if beats_md is None:
        return set()
    lines = read_utf8(beats_md).replace("\r\n", "\n").replace("\r", "\n").split("\n")
    in_cast_section = False
    section_lines: List[str] = []
    for line in lines:
        s = line.strip()
        if s.startswith("## "):
            in_cast_section = any(k in s for k in ("限定配角", "本卷配角", "单元配角"))
            continue
        if in_cast_section:
            section_lines.append(line)
    if not section_lines:
        return set()
    return _extract_names_from_text("\n".join(section_lines), allow_top_bullets=True)


def _add_cjk_ngrams(target: Set[str], text: str) -> None:
    for chunk in CJK_RUN_RE.findall(text):
        if len(chunk) < 2:
            continue
        target.add(chunk)
        for k in (2, 3, 4):
            if len(chunk) >= k:
                for i in range(len(chunk) - k + 1):
                    target.add(chunk[i : i + k])


def _extract_chapter_header_text(file_path: Path) -> str:
    """Extract YAML title/volume and leading markdown heading text from a chapter file."""
    lines = read_utf8(file_path).replace("\r\n", "\n").replace("\r", "\n").split("\n")
    parts: List[str] = []
    start_idx = 0
    if len(lines) > 1 and lines[0].strip() == "---":
        for k in range(1, len(lines)):
            if lines[k].strip() == "---":
                for m in range(1, k):
                    kv = re.match(r"^\s*(?:title|volume)\s*:\s*(.+?)\s*$", lines[m], re.IGNORECASE)
                    if kv:
                        parts.append(kv.group(1).strip(" \"'"))
                start_idx = k + 1
                break
    for line in lines[start_idx : start_idx + 10]:
        t = line.strip()
        if t.startswith("#"):
            parts.append(t.lstrip("#").strip())
            break
    return " ".join(parts)


def extract_scene_whitelist(
    book_dir: Optional[Path],
    chapter_path: Path,
    recent_files: List[Path],
) -> Set[str]:
    """Build residual scene whitelist from timeline-state.md, current volume beats, and chapter headers."""
    whitelist: Set[str] = set()

    # 1. Chapter titles & volume labels (current + recent)
    for fp in [chapter_path, *recent_files]:
        hdr = _extract_chapter_header_text(fp)
        if hdr:
            _add_cjk_ngrams(whitelist, hdr)

    if book_dir is None:
        return whitelist

    # 2. timeline-state.md structured columns (location, weather, geography endpoints, props)
    tl_path = find_book_file(book_dir, "02-meso/timeline-state.md", "05-timeline-state.md")
    if tl_path is not None:
        sec_kind = ""
        for raw_line in read_utf8(tl_path).replace("\r\n", "\n").replace("\r", "\n").split("\n"):
            s = raw_line.strip()
            if s.startswith("## "):
                if "时间线" in s or "1." in s:
                    sec_kind = "timeline"
                elif "地理" in s or "距离" in s or "2." in s:
                    sec_kind = "geo"
                elif "道具" in s or "物件" in s or "3." in s:
                    sec_kind = "prop"
                else:
                    sec_kind = ""
                continue
            if not (s.startswith("|") and s.endswith("|")):
                continue
            if re.match(r"^\|[\s:\-|]+\|$", s):
                continue
            cols = [c.strip() for c in s.strip("|").split("|")]
            if sec_kind == "timeline" and len(cols) >= 5:
                if "地点" in cols[3] or "天气" in cols[4]:
                    continue
                _add_cjk_ngrams(whitelist, cols[3])
                _add_cjk_ngrams(whitelist, cols[4])
            elif sec_kind == "geo" and len(cols) >= 1:
                if "起点" in cols[0]:
                    continue
                _add_cjk_ngrams(whitelist, cols[0])
            elif sec_kind == "prop" and len(cols) >= 1:
                if "物件名称" in cols[0]:
                    continue
                _add_cjk_ngrams(whitelist, cols[0])

    # 3. Current volume beats (structural fields only — avoid filtering ordinary narrative adverbs/tics)
    beats_path = find_volume_beats_file(book_dir, chapter_path)
    if beats_path is not None:
        raw_beats = read_utf8(beats_path).replace("\r\n", "\n").replace("\r", "\n")
        for line in raw_beats.split("\n"):
            st = line.strip()
            if st.startswith("#"):
                _add_cjk_ngrams(whitelist, st.lstrip("#"))
            elif "POV" in st or "视点人物" in st or "时间锚点" in st:
                _add_cjk_ngrams(whitelist, st)
            for rx in (
                r"\[空间动线[：:]([^\]]+)\]",
                r"\*\*([^*]{2,16})\*\*",
                r"「([^」]{2,14})」",
                r"《([^》]{2,14})》",
            ):
                for m in re.finditer(rx, st):
                    _add_cjk_ngrams(whitelist, m.group(1))

    return whitelist


def extract_domain_terms(book_dir: Optional[Path], char_names: Set[str]) -> Set[str]:
    terms: Set[str] = set(char_names)
    for n in char_names:
        if len(n) >= 3:
            for k in (2, 3, 4):
                for i in range(len(n) - k + 1):
                    terms.add(n[i : i + k])
    for rel_pair in (
        ("01-macro/bible.md", "00-bible.md"),
        ("01-macro/characters.md", "01-characters.md"),
        ("02-meso/timeline-state.md", "05-timeline-state.md"),
    ):
        p = find_book_file(book_dir, *rel_pair)
        if p is None:
            continue
        raw = read_utf8(p)
        for rx in (
            r"「([\u4e00-\u9fff]{2,10})」",
            r"《([\u4e00-\u9fff]{2,12})》",
            r"\*\*([\u4e00-\u9fff·\s]{2,12})\*\*",
            r"(?m)^\|\s*([^|\r\n]{2,12})\s*\|",
        ):
            for m in re.finditer(rx, raw):
                for chunk in CJK_RUN_RE.findall(m.group(1)):
                    terms.add(chunk)
                    if len(chunk) >= 3:
                        for k in (2, 3, 4):
                            for i in range(len(chunk) - k + 1):
                                terms.add(chunk[i : i + k])
    return terms


def check_punctuation_and_dialogue(prose_lines: List[Tuple[int, str]]) -> Tuple[List[str], int, int]:
    """Check balanced Chinese punctuation, half-width punctuation leakage, and unanchored dialogue runs."""
    warnings: List[str] = []
    high_add = 0
    med_add = 0

    pairs = [("“", "”", "双引号"), ("「", "」", "直角引号"), ("『", "』", "双直角引号"), ("《", "》", "书名号"), ("（", "）", "圆括号")]
    consec_pure_dlg = 0
    pure_dlg_start_line = 0

    for idx, (ln, text) in enumerate(prose_lines):
        next_text = prose_lines[idx + 1][1] if (idx + 1) < len(prose_lines) else ""
        # 1. Pair balance
        for op, cl, label in pairs:
            depth = 0
            bad_close = False
            for ch in text:
                if ch == op:
                    depth += 1
                elif ch == cl:
                    depth -= 1
                    if depth < 0:
                        bad_close = True
                        break
            if bad_close:
                high_add += 1
                warnings.append(f"[HIGH] Line {ln}: Unmatched closing {label} '{cl}'")
            elif depth > 0:
                # Chinese multi-paragraph quote convention: only open quote without close is valid if next para starts with open quote
                if op == "“" and next_text.startswith("“"):
                    continue
                high_add += 1
                warnings.append(f"[HIGH] Line {ln}: Unclosed {label} '{op}'")

        # 2. Half-width punctuation mixed with CJK
        hw_matches = HALF_WIDTH_PUNCT_RE.findall(text)
        if hw_matches:
            med_add += 1
            sample = ", ".join(hw_matches[:3])
            warnings.append(f"[MED] Line {ln}: Half-width punctuation inside Chinese prose: {sample}")

        # 3. Pure unanchored dialogue streaks (>= 6 consecutive paragraphs)
        stripped = text.strip()
        is_pure_dlg = (
            (stripped.startswith("“") and stripped.endswith("”") and stripped.count("“") == 1 and stripped.count("”") == 1)
            or (stripped.startswith("「") and stripped.endswith("」") and stripped.count("「") == 1 and stripped.count("」") == 1)
        )
        if is_pure_dlg:
            if consec_pure_dlg == 0:
                pure_dlg_start_line = ln
            consec_pure_dlg += 1
        else:
            if consec_pure_dlg >= 6:
                med_add += 1
                warnings.append(
                    f"[MED] Lines L{pure_dlg_start_line}-L{prose_lines[idx - 1][0]}: {consec_pure_dlg} consecutive pure dialogue lines without action/speaker anchor"
                )
            consec_pure_dlg = 0

    if consec_pure_dlg >= 6:
        med_add += 1
        warnings.append(
            f"[MED] Lines L{pure_dlg_start_line}-L{prose_lines[-1][0]}: {consec_pure_dlg} consecutive pure dialogue lines without action/speaker anchor"
        )

    return warnings, high_add, med_add


def check_character_typos(prose_lines: List[Tuple[int, str]], char_names: Set[str]) -> Tuple[List[str], int]:
    """Detect likely 1-char near-miss typos for 3-char canonical character names."""
    warnings: List[str] = []
    med_add = 0
    three_char_names = sorted(n for n in char_names if len(n) == 3)
    if not three_char_names:
        return warnings, 0

    # Sort all canonical names longest-first for masking
    mask_names = sorted(char_names, key=len, reverse=True)
    mask_re = re.compile("|".join(re.escape(n) for n in mask_names)) if mask_names else None
    seen_hits: Set[Tuple[int, str, str]] = set()

    for ln, text in prose_lines:
        masked = mask_re.sub(lambda m: "#" * len(m.group(0)), text) if mask_re else text
        for run in CJK_RUN_RE.findall(masked):
            if len(run) < 3:
                continue
            for i in range(len(run) - 2):
                cand = run[i : i + 3]
                if cand in char_names:
                    continue
                for canon in three_char_names:
                    # Match AB? or A?C (strictly require surname A to match to keep false positives near zero),
                    # OR ?BC when first char is NOT a common verb/function char and BC is not a common bigram.
                    same_ab = cand[0] == canon[0] and cand[1] == canon[1] and cand[2] != canon[2]
                    same_ac = cand[0] == canon[0] and cand[2] == canon[2] and cand[1] != canon[1]
                    same_bc = cand[0] != canon[0] and cand[1] == canon[1] and cand[2] == canon[2]

                    if same_ab and cand[2] in TYPO_COMMON_EDGE_CHARS:
                        continue
                    if same_ac and cand[1] in TYPO_COMMON_EDGE_CHARS:
                        continue
                    if same_bc:
                        if cand[0] in TYPO_COMMON_EDGE_CHARS or canon[1:] in TYPO_COMMON_BIGRAMS:
                            continue
                        if cand[:2] in TYPO_COMMON_BIGRAMS or cand[1:] in TYPO_COMMON_BIGRAMS:
                            continue
                    if not (same_ab or same_ac or same_bc):
                        continue
                    # Avoid boundary noise where the first 2 chars form a normal bigram and diff char is generic
                    if same_ab and cand[1:] in TYPO_COMMON_BIGRAMS:
                        continue
                    key = (ln, cand, canon)
                    if key not in seen_hits:
                        seen_hits.add(key)
                        med_add += 1
                        warnings.append(f"Line {ln}: Possible typo '{cand}' (near character '{canon}')")
    return warnings, med_add


def check_local_repetition(
    prose_lines: List[Tuple[int, str]],
    domain_terms: Set[str],
    window_chars: int = 500,
    step_chars: int = 250,
) -> Tuple[List[str], int]:
    """Sliding-window 2-4 char CJK n-gram repetition radar (0-token dynamic tic detector)."""
    stream_chars: List[str] = []
    stream_lines: List[int] = []
    for ln, text in prose_lines:
        clean = re.sub(r"\s+", "", text)
        for ch in clean:
            stream_chars.append(ch)
            stream_lines.append(ln)
    total = len(stream_chars)
    if total < 120:
        return [], 0

    full_stream = "".join(stream_chars)
    best_hits: Dict[str, Tuple[int, int, int]] = {}  # phrase -> (max_count, start_line, end_line)

    starts = list(range(0, max(1, total - window_chars + 1), step_chars))
    if not starts:
        starts = [0]

    for st in starts:
        ed = min(total, st + window_chars)
        seg = full_stream[st:ed]
        counts: Counter[str] = Counter()
        for run in CJK_RUN_RE.findall(seg):
            rlen = len(run)
            if rlen < 2:
                continue
            for n in (2, 3, 4):
                if rlen < n:
                    continue
                for i in range(rlen - n + 1):
                    gram = run[i : i + n]
                    if gram in REP_STOPWORDS or gram in domain_terms:
                        continue
                    # Skip grams that are purely structural/function chars
                    if gram[0] in REP_STOPWORDS_CHARS or gram[-1] in REP_STOPWORDS_CHARS:
                        continue
                    if n == 2 and gram[0] == gram[1]:
                        # Skip natural reduplicated sound/state words unless extreme (>=5)
                        pass
                    counts[gram] += 1

        start_ln = stream_lines[st]
        end_ln = stream_lines[ed - 1]
        for gram, cnt in counts.items():
            threshold = 3 if len(gram) >= 3 else 4
            if len(gram) == 2 and gram[0] == gram[1]:
                threshold = 5
            if cnt >= threshold:
                prev = best_hits.get(gram)
                if prev is None or cnt > prev[0]:
                    best_hits[gram] = (cnt, start_ln, end_ln)

    # Suppress shorter sub-phrases completely explained by a longer flagged phrase with same/higher frequency
    phrases_sorted = sorted(best_hits.keys(), key=lambda s: (-len(s), -best_hits[s][0], s))
    kept: List[Tuple[str, int, int, int]] = []
    for p in phrases_sorted:
        cnt, sl, el = best_hits[p]
        subsumed = False
        for kp, kcnt, _, _ in kept:
            if p in kp and kcnt >= cnt:
                subsumed = True
                break
        if not subsumed:
            kept.append((p, cnt, sl, el))

    # Keep top 8 highest-signal entries to avoid noise
    kept.sort(key=lambda x: (-x[1], -len(x[0]), x[2]))
    kept = kept[:8]

    warnings: List[str] = []
    med_add = 0
    for phrase, cnt, sl, el in kept:
        tag = "MED" if cnt >= 5 else "INFO"
        if cnt >= 5:
            med_add += 1
        line_span = f"L{sl}" if sl == el else f"L{sl}-L{el}"
        warnings.append(f"[{tag}] {line_span}: '{phrase}' repeats {cnt}x within {window_chars}-char window")
    return warnings, med_add


TRIVIAL_DISTANCES = {"一步", "两步", "三步", "半步", "一尺", "半尺"}


def check_timeline_anchors(
    prose_lines: List[Tuple[int, str]],
    timeline_md: Optional[Path],
) -> List[Dict]:
    """Extract date/shichen/countdown/distance anchors and cross-check against timeline-state.md."""
    known_text = read_utf8(timeline_md) if timeline_md is not None else ""
    anchors: List[Dict] = []
    seen: Set[Tuple[str, str]] = set()
    patterns = (
        ("date", DATE_RE),
        ("time", SHICHEN_RE),
        ("countdown", COUNTDOWN_RE),
        ("distance", DISTANCE_RE),
    )
    for ln, text in prose_lines:
        for kind, rx in patterns:
            for m in rx.finditer(text):
                val = m.group(0).strip()
                if kind == "distance" and val in TRIVIAL_DISTANCES:
                    continue
                key = (kind, val)
                if key in seen:
                    continue
                seen.add(key)
                if timeline_md is None:
                    status = "no-ledger"
                elif val in known_text:
                    status = "logged"
                else:
                    status = "new"
                anchors.append({"kind": kind, "value": val, "line": ln, "status": status})
    return anchors


def check_scene_break_spacing(file_path: Path) -> Tuple[List[str], int]:
    """Ensure every body scene divider (---, ***, etc.; excluding top YAML frontmatter) has exactly 2 blank lines above and below."""
    lines = read_utf8(file_path).replace("\r\n", "\n").replace("\r", "\n").split("\n")
    start_idx = 0
    if len(lines) > 1 and lines[0].strip() == "---":
        for k in range(1, len(lines)):
            if lines[k].strip() == "---":
                start_idx = k + 1
                break
    warnings: List[str] = []
    high_add = 0
    n = len(lines)
    for i in range(start_idx, n):
        trimmed = lines[i].strip()
        if not SCENE_BREAK_RE.match(trimmed):
            continue
        j = i - 1
        blank_before = 0
        while j >= start_idx and lines[j].strip() == "":
            blank_before += 1
            j -= 1
        has_prev = j >= start_idx

        k = i + 1
        blank_after = 0
        while k < n and lines[k].strip() == "":
            blank_after += 1
            k += 1
        has_next = k < n

        if (has_prev and blank_before != 2) or (has_next and blank_after != 2):
            high_add += 1
            warnings.append(
                f"[HIGH] Line {i + 1}: Scene divider '{trimmed}' must have exactly 2 blank lines above and 2 blank lines below "
                f"(found {blank_before} above, {blank_after} below)"
            )
    return warnings, high_add


def extract_prose_lines(file_path: Path) -> List[Tuple[int, str]]:
    all_lines = read_utf8(file_path).replace("\r\n", "\n").replace("\r", "\n").split("\n")
    start_idx = 0
    if len(all_lines) > 1 and all_lines[0].strip() == "---":
        for k in range(1, len(all_lines)):
            if all_lines[k].strip() == "---":
                start_idx = k + 1
                break
    prose: List[Tuple[int, str]] = []
    for i in range(start_idx, len(all_lines)):
        trimmed = all_lines[i].strip()
        if not trimmed or SCENE_BREAK_RE.match(trimmed) or is_chapter_heading(trimmed):
            continue
        cleaned = strip_inline_markdown(trimmed)
        if cleaned:
            prose.append((i + 1, cleaned))
    return prose


def _chapter_natural_key(path: Path) -> str:
    return re.sub(r"\d+", lambda m: m.group(0).zfill(8), path.stem).lower()


def find_recent_chapters(chapter_path: Path, count: int) -> List[Path]:
    """Return up to `count` immediately preceding chapter .md/.txt files in the same folder."""
    if count <= 0:
        return []
    parent = chapter_path.parent
    if not parent.is_dir():
        return []
    siblings = sorted(
        (
            p
            for p in parent.iterdir()
            if p.is_file()
            and p.suffix.lower() in (".md", ".txt")
            and p.name.lower() != "readme.md"
        ),
        key=_chapter_natural_key,
    )
    resolved_target = chapter_path.resolve()
    try:
        idx = next(i for i, p in enumerate(siblings) if p.resolve() == resolved_target)
    except StopIteration:
        return []
    start = max(0, idx - count)
    return siblings[start:idx]


def extract_chapter_ngrams(prose_lines: List[Tuple[int, str]], domain_terms: Set[str]) -> Counter[str]:
    """Count non-domain, non-stopword 2-4 char CJK n-grams inside a single chapter."""
    counts: Counter[str] = Counter()
    for _, text in prose_lines:
        for run in CJK_RUN_RE.findall(text):
            rlen = len(run)
            if rlen < 2:
                continue
            for n in (2, 3, 4):
                if rlen < n:
                    continue
                for i in range(rlen - n + 1):
                    gram = run[i : i + n]
                    if gram in REP_STOPWORDS or gram in domain_terms:
                        continue
                    if gram[0] in REP_STOPWORDS_CHARS or gram[-1] in REP_STOPWORDS_CHARS:
                        continue
                    if len(gram) == 2 and gram[0] == gram[1]:
                        continue
                    counts[gram] += 1
    return counts


def _count_actor_proximity_hits(
    all_prose: List[List[Tuple[int, str]]],
    phrases: Set[str],
    char_names: Set[str],
) -> Counter[str]:
    """Count occurrences of each phrase inside the 12-char window immediately following a character/pronoun."""
    actors = sorted(char_names | {"他", "她", "它", "我", "你"}, key=len, reverse=True)
    actor_re = re.compile("|".join(re.escape(a) for a in actors))
    hits: Counter[str] = Counter()
    for ch_lines in all_prose:
        for _, text in ch_lines:
            # Merge overlapping 12-char windows after actor mentions on this line
            spans: List[Tuple[int, int]] = []
            for m in actor_re.finditer(text):
                st = m.end()
                ed = min(len(text), st + 12)
                if st >= ed:
                    continue
                if spans and st <= spans[-1][1]:
                    spans[-1] = (spans[-1][0], max(spans[-1][1], ed))
                else:
                    spans.append((st, ed))
            for st, ed in spans:
                win = text[st:ed]
                for p in phrases:
                    c = win.count(p)
                    if c:
                        hits[p] += c
    return hits


def check_cross_chapter_fatigue(
    current_prose: List[Tuple[int, str]],
    recent_files: List[Path],
    filter_terms: Set[str],
    char_names: Set[str],
) -> Tuple[List[Dict], int]:
    """Purely dynamic, zero-hardcoded-wordlist advisory radar ([INFO]) weighted toward actor-proximity tics."""
    if len(recent_files) < 2:
        return [], 0

    prev_prose = [extract_prose_lines(rf) for rf in recent_files]
    all_prose = prev_prose + [current_prose]
    prev_counts = [extract_chapter_ngrams(pl, filter_terms) for pl in prev_prose]
    curr_counts = extract_chapter_ngrams(current_prose, filter_terms)
    all_counts = prev_counts + [curr_counts]
    ch_labels = [rf.stem for rf in recent_files] + ["current"]

    candidates: List[Dict] = []
    for gram, curr_c in curr_counts.items():
        if curr_c < 2:
            continue
        prev_ge2 = sum(1 for pc in prev_counts if pc.get(gram, 0) >= 2)
        chapters_with_hit = sum(1 for c in all_counts if c.get(gram, 0) >= 1)
        total_c = sum(c.get(gram, 0) for c in all_counts)
        if prev_ge2 >= 2 or (total_c >= 8 and chapters_with_hit >= 3):
            per_ch = {lbl: c.get(gram, 0) for lbl, c in zip(ch_labels, all_counts) if c.get(gram, 0) > 0}
            candidates.append(
                {
                    "phrase": gram,
                    "current_count": curr_c,
                    "total_count": total_c,
                    "chapters_hit": chapters_with_hit,
                    "window_size": len(all_counts),
                    "breakdown": per_ch,
                }
            )

    # Suppress shorter sub-phrases completely explained by a longer flagged phrase with same/higher total
    candidates.sort(key=lambda x: (-len(x["phrase"]), -x["total_count"], x["phrase"]))
    kept: List[Dict] = []
    for cand in candidates:
        p = cand["phrase"]
        if any(p in k["phrase"] and k["total_count"] >= cand["total_count"] for k in kept):
            continue
        kept.append(cand)

    if kept:
        actor_counts = _count_actor_proximity_hits(all_prose, {k["phrase"] for k in kept}, char_names)
        for item in kept:
            ah = actor_counts.get(item["phrase"], 0)
            ratio = round(ah / max(1, item["total_count"]), 2)
            item["actor_hits"] = ah
            item["actor_ratio"] = ratio
            item["focus"] = "actor" if (ratio >= 0.35 or ah >= 3) else "general"
            item["severity"] = "INFO"

    kept.sort(
        key=lambda x: (
            0 if x["focus"] == "actor" else 1,
            -x["actor_hits"],
            -x["total_count"],
            -x["chapters_hit"],
            -len(x["phrase"]),
            x["phrase"],
        )
    )
    kept = kept[:10]
    # Purely advisory [INFO] radar — never inflates MED/VERDICT on legitimate multi-chapter scenes
    return kept, 0


def check_dialogue_emotion_tags(prose_lines: List[Tuple[int, str]]) -> Tuple[Dict, List[str], int]:
    """Check what share of dialogue paragraphs rely on generic Chinese emotion-adverb speech tags."""
    dlg_paras = 0
    tagged_paras = 0
    sample_lines: List[str] = []
    for ln, text in prose_lines:
        if not DIALOGUE_RE.search(text):
            continue
        dlg_paras += 1
        narration = DIALOGUE_RE.sub(" ", text)
        m = DIALOGUE_EMOTION_TAG_RE.search(narration)
        if m:
            tagged_paras += 1
            if len(sample_lines) < 6:
                sample_lines.append(f"L{ln}:{m.group(0)}")
    ratio = round(tagged_paras / dlg_paras, 4) if dlg_paras > 0 else 0.0
    stats = {
        "dialogue_paragraphs": dlg_paras,
        "emotion_tagged_paragraphs": tagged_paras,
        "ratio": ratio,
        "samples": sample_lines,
    }
    warnings: List[str] = []
    med_add = 0
    if dlg_paras >= 6 and ratio >= 0.30:
        med_add += 1
        sample_str = ", ".join(sample_lines)
        warnings.append(
            f"[MED] Emotion-tagged speech guides cover {ratio*100:.1f}% ({tagged_paras}/{dlg_paras}) of dialogue paragraphs "
            f"(>=30% threshold). Vary via dialogue rhythm, unexpected choices, or attention shifts: {sample_str}"
        )
    return stats, warnings, med_add


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Quantitative style, AI-cliche, punctuation, typo, repetition, fatigue & timeline linter for novel chapters."
    )
    parser.add_argument("--chapter", required=True, help="Path to chapter .md or .txt file")
    parser.add_argument("--metrics", default="", help="Optional path to metrics.json")
    parser.add_argument("--profile-dir", default="", help="Optional style profile directory")
    parser.add_argument("--cliches", default="", help="Optional path to ai_cliches.json")
    parser.add_argument("--local-cliches", default="", help="Optional path to local cliches JSON")
    parser.add_argument("--book-dir", default="", help="Optional book root dir (auto-inferred when omitted)")
    parser.add_argument("--recent-chapters", type=int, default=3, help="Preceding chapters to scan for dynamic fatigue (default: 3; 0 disables)")
    parser.add_argument("--json", action="store_true", help="Output structured JSON")
    args = parser.parse_args(argv)

    chapter_path = Path(args.chapter).resolve()
    if not chapter_path.exists():
        print(f"ERROR: ChapterPath not found: {chapter_path}", file=sys.stderr)
        return 1

    profile_dir = Path(args.profile_dir).resolve() if args.profile_dir else None
    if profile_dir is not None and not profile_dir.is_dir():
        print(f"ERROR: ProfileDir not found: {profile_dir}", file=sys.stderr)
        return 1

    metrics_path: Optional[Path] = Path(args.metrics).resolve() if args.metrics else None
    if metrics_path is None and profile_dir is not None:
        micro_metrics = profile_dir / "03-micro" / "metrics.json"
        metrics_path = micro_metrics if micro_metrics.is_file() else (profile_dir / "metrics.json")
    if metrics_path is not None and not metrics_path.is_file():
        print(f"ERROR: MetricsPath not found: {metrics_path}", file=sys.stderr)
        return 1

    if args.cliches:
        cliches_path = Path(args.cliches).resolve()
    else:
        cliches_path = (Path(__file__).resolve().parent / ".." / "resources" / "ai_cliches.json").resolve()
    if not cliches_path.is_file():
        print(f"ERROR: ClichesPath not found: {cliches_path}", file=sys.stderr)
        return 1

    local_cliches_path: Optional[Path] = None
    if args.local_cliches:
        local_cliches_path = Path(args.local_cliches).resolve()
        if not local_cliches_path.is_file():
            print(f"ERROR: LocalClichesPath not found: {local_cliches_path}", file=sys.stderr)
            return 1
    else:
        default_local = Path("ink-loom.cliches.local.json").resolve()
        if default_local.is_file():
            local_cliches_path = default_local

    book_dir = infer_book_dir(chapter_path, args.book_dir)
    characters_md = find_book_file(book_dir, "01-macro/characters.md", "01-characters.md")
    timeline_md = find_book_file(book_dir, "02-meso/timeline-state.md", "05-timeline-state.md")

    prose_lines = extract_prose_lines(chapter_path)

    para_lengths: List[float] = []
    sentence_lengths: List[float] = []
    sentence_line_nums: List[int] = []
    total_chars = 0
    dialogue_chars = 0
    excl_count = 0

    for ln, line in prose_lines:
        clean_line = re.sub(r"\s+", "", line)
        if not clean_line:
            continue
        total_chars += len(clean_line)
        para_lengths.append(float(len(clean_line)))
        for m in DIALOGUE_RE.findall(line):
            dialogue_chars += len(re.sub(r"\s+", "", m))
        excl_count += len(re.findall(r"[！!]", line))
        for part in SENTENCE_SPLIT_RE.split(line):
            s_clean = SENTENCE_STRIP_RE.sub("", part)
            if s_clean:
                sentence_lengths.append(float(len(s_clean)))
                sentence_line_nums.append(ln)

    sent_median = percentile(sorted(sentence_lengths), 0.50)
    para_median = percentile(sorted(para_lengths), 0.50)
    sent_denom = max(1, len(sentence_lengths))
    short_ratio = round(sum(1 for x in sentence_lengths if x <= 12) / sent_denom, 4)
    long_ratio = round(sum(1 for x in sentence_lengths if x >= 35) / sent_denom, 4)
    dlg_ratio = round(dialogue_chars / max(1, total_chars), 4)
    excl_per_1k = round(excl_count / max(0.001, total_chars / 1000.0), 2)

    high_issues = 0
    med_issues = 0

    # AI cliches (built-in + optional local dictionary)
    cliche_hits: List[Dict] = []
    cliche_obj = json.loads(read_utf8(cliches_path))
    all_categories: List[Dict] = list(cliche_obj.get("categories") or [])
    if local_cliches_path is not None:
        local_obj = json.loads(read_utf8(local_cliches_path))
        if isinstance(local_obj.get("categories"), list):
            all_categories.extend(local_obj["categories"])

    for cat in all_categories:
        patterns = [str(p) for p in (cat.get("patterns") or []) if str(p).strip()]
        if not patterns:
            continue
        matches_list: List[Dict] = []
        for ln, text in prose_lines:
            line_matches = []
            for pat in patterns:
                for m in re.finditer(pat, text):
                    line_matches.append((m.start(), m.end(), m.end() - m.start(), m.group(0)))
            line_matches.sort(key=lambda x: (x[0], -x[2]))
            accepted: List[Tuple[int, int]] = []
            for s_idx, e_idx, _, val in line_matches:
                if any(s_idx < ae and e_idx > as_ for as_, ae in accepted):
                    continue
                accepted.append((s_idx, e_idx))
                matches_list.append({"line": ln, "match": val})
        max_allowed = int(cat.get("max_allowed", 0))
        if len(matches_list) > max_allowed:
            severity = str(cat.get("severity", "MED"))
            if severity == "HIGH":
                high_issues += 1
            else:
                med_issues += 1
            cliche_hits.append(
                {
                    "category": cat.get("category", ""),
                    "label": cat.get("label", ""),
                    "severity": severity,
                    "count": len(matches_list),
                    "max_allowed": max_allowed,
                    "hint": cat.get("hint", ""),
                    "occurrences": matches_list,
                }
            )

    # Structural monotony checks
    structure_warnings: List[str] = []
    if total_chars == 0:
        high_issues += 1
        structure_warnings.append("Chapter contains no prose content (0 non-whitespace chars)")

    consec_opener = 1
    prev_opener = ""
    for ln, text in prose_lines:
        clean = re.sub(r"^[\s“「『]+", "", text)
        opener = clean[:2] if len(clean) >= 2 else clean
        if opener and opener == prev_opener:
            consec_opener += 1
            if consec_opener == 3:
                med_issues += 1
                structure_warnings.append(f"Line {ln}: 3+ consecutive paragraphs start with '{opener}'")
        else:
            consec_opener = 1
            prev_opener = opener

    i = 0
    while i <= len(sentence_lengths) - 5:
        win = sentence_lengths[i : i + 5]
        wmin, wmax = min(win), max(win)
        if (wmax - wmin) <= 6 and wmax >= 15:
            med_issues += 1
            sl, el = sentence_line_nums[i], sentence_line_nums[i + 4]
            tag = f"Line {sl}" if sl == el else f"Lines L{sl}-L{el}"
            structure_warnings.append(
                f"{tag}: 5+ consecutive sentences with near-identical length (range {int(wmin)}-{int(wmax)} chars)"
            )
            i += 5
        else:
            i += 1

    for ln, text in prose_lines:
        for cl in CLAUSE_SPLIT_RE.split(text):
            cl_trim = cl.strip()
            if len(cl_trim) < 12:
                continue
            de_count = cl_trim.count("的")
            if de_count >= 3:
                med_issues += 1
                preview = cl_trim[:24] + "..." if len(cl_trim) > 24 else cl_trim
                structure_warnings.append(
                    f"Line {ln}: Dense nested '的' modifier stack ({de_count} in one clause): {preview}"
                )

    # Enhanced static checks
    punct_warnings, p_high, p_med = check_punctuation_and_dialogue(prose_lines)
    sb_warnings, sb_high = check_scene_break_spacing(chapter_path)
    punct_warnings.extend(sb_warnings)
    high_issues += p_high + sb_high
    med_issues += p_med

    recent_files = find_recent_chapters(chapter_path, args.recent_chapters)
    beats_md = find_volume_beats_file(book_dir, chapter_path)
    char_names = extract_character_names(characters_md) | extract_volume_character_names(beats_md)
    domain_terms = extract_domain_terms(book_dir, char_names)
    scene_whitelist = extract_scene_whitelist(book_dir, chapter_path, recent_files)
    rep_filter_terms = domain_terms | scene_whitelist

    typo_warnings, t_med = check_character_typos(prose_lines, char_names)
    med_issues += t_med

    rep_warnings, r_med = check_local_repetition(prose_lines, rep_filter_terms)
    med_issues += r_med

    fatigue_hits, f_med = check_cross_chapter_fatigue(prose_lines, recent_files, rep_filter_terms, char_names)
    med_issues += f_med

    dlg_tag_stats, char_warnings, c_med = check_dialogue_emotion_tags(prose_lines)
    med_issues += c_med

    timeline_anchors = check_timeline_anchors(prose_lines, timeline_md)

    # Metric target checks
    metric_warnings: List[str] = []
    if metrics_path is not None:
        m_obj = json.loads(read_utf8(metrics_path))
        targets = m_obj.get("recommended_targets")
        if not isinstance(targets, dict):
            print(f"ERROR: Invalid metrics file (missing recommended_targets): {metrics_path}", file=sys.stderr)
            return 1

        sent_range = targets.get("sentence_length_median_range")
        if isinstance(sent_range, list) and len(sent_range) >= 2:
            if sent_median < sent_range[0] or sent_median > sent_range[1]:
                med_issues += 1
                metric_warnings.append(f"Sentence median {sent_median} outside target [{sent_range[0]}, {sent_range[1]}]")

        para_range = targets.get("paragraph_length_median_range")
        if isinstance(para_range, list) and len(para_range) >= 2:
            if para_median < para_range[0] or para_median > para_range[1]:
                med_issues += 1
                metric_warnings.append(f"Paragraph median {para_median} outside target [{para_range[0]}, {para_range[1]}]")

        short_min = targets.get("short_sentence_ratio_min")
        if short_min is not None and short_ratio < short_min:
            med_issues += 1
            metric_warnings.append(f"Short sentence ratio {short_ratio*100:.1f}% below min {short_min*100:.1f}%")

        long_max = targets.get("long_sentence_ratio_max")
        if long_max is not None and long_ratio > long_max:
            med_issues += 1
            metric_warnings.append(f"Long sentence ratio {long_ratio*100:.1f}% above max {long_max*100:.1f}%")

        dlg_range = targets.get("dialogue_char_ratio_range")
        if isinstance(dlg_range, list) and len(dlg_range) >= 2:
            if dlg_ratio < dlg_range[0] or dlg_ratio > dlg_range[1]:
                med_issues += 1
                metric_warnings.append(
                    f"Dialogue ratio {dlg_ratio*100:.1f}% outside target [{dlg_range[0]*100:.1f}%, {dlg_range[1]*100:.1f}%]"
                )

        excl_max = targets.get("exclamation_per_1k_max")
        if excl_max is not None and excl_per_1k > excl_max:
            med_issues += 1
            metric_warnings.append(f"Exclamation density {excl_per_1k}/1k above max {excl_max}/1k")

    verdict = "PASS"
    if high_issues > 0 or med_issues >= 3:
        verdict = "NEEDS_REVISION"
    elif med_issues > 0:
        verdict = "WARN"

    result = {
        "chapter": str(chapter_path),
        "book_dir": str(book_dir) if book_dir is not None else "",
        "verdict": verdict,
        "high_issues": high_issues,
        "med_issues": med_issues,
        "local_cliches_loaded": local_cliches_path is not None,
        "characters_loaded": len(char_names),
        "timeline_loaded": timeline_md is not None,
        "recent_chapters_scanned": [p.name for p in recent_files],
        "metrics": {
            "total_non_ws_chars": total_chars,
            "paragraph_count": len(para_lengths),
            "sentence_count": len(sentence_lengths),
            "sentence_length_median": sent_median,
            "paragraph_length_median": para_median,
            "short_sentence_ratio": short_ratio,
            "long_sentence_ratio": long_ratio,
            "dialogue_char_ratio": dlg_ratio,
            "exclamation_per_1k": excl_per_1k,
        },
        "cliche_hits": cliche_hits,
        "metric_warnings": metric_warnings,
        "structure_warnings": structure_warnings,
        "punctuation_warnings": punct_warnings,
        "name_typo_warnings": typo_warnings,
        "local_repetition_warnings": rep_warnings,
        "cross_chapter_fatigue": fatigue_hits,
        "dialogue_emotion_tag_stats": dlg_tag_stats,
        "characterization_warnings": char_warnings,
        "timeline_anchors": timeline_anchors,
    }

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    print(f"VERDICT: {verdict} (HIGH={high_issues}, MED={med_issues})")
    extras = []
    if local_cliches_path is not None:
        extras.append("LocalCliches: loaded")
    if char_names:
        extras.append(f"CharsDB: {len(char_names)}")
    if timeline_md is not None:
        extras.append("TimelineDB: loaded")
    if recent_files:
        extras.append(f"RecentCh: {len(recent_files)}")
    extra_str = (" | " + " | ".join(extras)) if extras else ""
    print(
        f"Metrics -> Chars: {total_chars} | SentMed: {sent_median} | ParaMed: {para_median} "
        f"| ShortSent: {short_ratio*100:.1f}% | LongSent: {long_ratio*100:.1f}% "
        f"| Dlg: {dlg_ratio*100:.1f}% | Excl/1k: {excl_per_1k}{extra_str}"
    )

    if cliche_hits:
        print("\n[AI Cliche Violations]")
        for hit in cliche_hits:
            locs = "; ".join(f"L{o['line']}: {o['match']}" for o in hit["occurrences"])
            print(f"  - [{hit['severity']}] {hit['category']} ({hit['count']}/{hit['max_allowed']}): {locs}")
    if metric_warnings:
        print("\n[Metric Drift Warnings]")
        for w in metric_warnings:
            print(f"  - {w}")
    if structure_warnings:
        print("\n[Structure & Rhythm Warnings]")
        for w in structure_warnings:
            print(f"  - {w}")
    if punct_warnings:
        print("\n[Punctuation & Formatting Checks]")
        for w in punct_warnings:
            print(f"  - {w}")
    if typo_warnings:
        print("\n[Character Name Typo Radar]")
        for w in typo_warnings:
            print(f"  - {w}")
    if rep_warnings:
        print("\n[Local Repetition Radar]")
        for w in rep_warnings:
            print(f"  - {w}")
    if fatigue_hits:
        print("\n[Cross-Chapter Fatigue Radar]")
        for item in fatigue_hits:
            bd = ", ".join(f"{k}:{v}" for k, v in item["breakdown"].items())
            focus_tag = "人物" if item.get("focus") == "actor" else "通用"
            actor_info = f", actor={item.get('actor_hits', 0)}" if item.get("actor_hits", 0) > 0 else ""
            print(
                f"  - [{item['severity']}][{focus_tag}] '{item['phrase']}' across {item['chapters_hit']}/{item['window_size']} ch "
                f"(total={item['total_count']}, cur={item['current_count']}{actor_info}): {bd}"
            )
    if char_warnings:
        print("\n[Characterization & Emotion Checks]")
        for w in char_warnings:
            print(f"  - {w}")
    if timeline_anchors:
        new_items = [a for a in timeline_anchors if a["status"] == "new"]
        logged_items = [a for a in timeline_anchors if a["status"] == "logged"]
        no_ledger = [a for a in timeline_anchors if a["status"] == "no-ledger"]
        print("\n[Timeline & Distance Pre-Check]")
        if no_ledger:
            preview = ", ".join(f"L{a['line']}:{a['value']}" for a in no_ledger[:12])
            print(f"  - Anchors ({len(no_ledger)}, no ledger): {preview}")
        else:
            if new_items:
                preview = ", ".join(f"L{a['line']}:{a['value']}" for a in new_items[:12])
                print(f"  - [NEW / 待核对] ({len(new_items)}): {preview}")
            if logged_items:
                preview = ", ".join(f"L{a['line']}:{a['value']}" for a in logged_items[:12])
                print(f"  - [LOGGED / 已入账] ({len(logged_items)}): {preview}")

    print("\nNote: Quantitative PASS only checks rhythm & cliches; complete the Editorial Audit Gate (fluency + spatio-temporal logic) before finalizing.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
