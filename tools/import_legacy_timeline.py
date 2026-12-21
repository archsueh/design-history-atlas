#!/usr/bin/env python3
"""Import the legacy interactive graphic-design timeline into structured JSON.

The source HTML is a one-off local study page.  This parser keeps its editorial
order and converts the inline DETAIL/NOTES objects into data consumed by the
native timeline view.  The original file remains in private-data/legacy-html/.
"""

from __future__ import annotations

import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "private-data" / "legacy-html" / "设计史交互知识库.html"
OUTPUT = ROOT / "private-data" / "design-timeline.json"

PHASES = {
    "victorian": 1,
    "crafts": 2,
    "artnouveau": 3,
    "glasgow": 3,
    "jugend": 3,
    "wiener": 3,
    "expressionism": 4,
    "plakatstil": 3,
    "futurism": 4,
    "vorticism": 4,
    "constructivism": 4,
    "destijl": 4,
    "dada": 4,
    "bauhaus": 4,
    "newtypo": 4,
    "artdeco": 4,
    "heroic": 5,
    "streamline": 5,
    "latemodern": 6,
    "corporate": 5,
    "swiss": 5,
    "revival": 6,
    "japanese": 6,
    "psychedelia": 6,
    "basel": 6,
    "punk": 6,
    "postmodern": 5,
    "memphis": 5,
    "decon": 7,
    "digital": 7,
    "chaos": 7,
    "simplicity": 7,
}

CHAPTERS = [
    {"id": "all", "label": "全部"},
    {"id": "1-4", "label": "第1–4章 · 前现代与改革"},
    {"id": "5", "label": "第5章 · 现代主义"},
    {"id": "6", "label": "第6章 · 工业设计"},
    {"id": "7", "label": "第7章 · 消费时代"},
    {"id": "8", "label": "第8章 · 后现代"},
    {"id": "9", "label": "第9章 · 汽车设计"},
    {"id": "10", "label": "第10章 · 各国设计（一）"},
    {"id": "11", "label": "第11章 · 各国设计（二）"},
]

PHASE_META = [
    {"id": 1, "label": "维多利亚", "color": "#6b4c7a"},
    {"id": 2, "label": "英国/工艺", "color": "#4a6e8a"},
    {"id": 3, "label": "新艺术运动", "color": "#3d8a7a"},
    {"id": 4, "label": "现代主义", "color": "#4a8a5a"},
    {"id": 5, "label": "战后现代", "color": "#8a9a44"},
    {"id": 6, "label": "当代过渡", "color": "#c28a2e"},
    {"id": 7, "label": "数字/解构", "color": "#c45a3a"},
]

YEAR_RE = re.compile(r"(\d{4})\s*[–—-]\s*(\d{4})?\s*(\+)?")
FIELD_RE = {
    "title": re.compile(r'title:\s*"((?:\\.|[^"\\])*)"'),
    "people": re.compile(r"people:\s*\[(.*?)\]", re.S),
    "works": re.compile(r"works:\s*\[(.*?)\]", re.S),
    "evaluation": re.compile(r"eval:\s*\[(.*?)\]", re.S),
    "chapter": re.compile(r'ch:\s*"([^"]*)"'),
    "region": re.compile(r'region:\s*"([^"]*)"'),
}


def block_between(text: str, marker: str, closing: str = "};") -> str:
    start = text.index(marker) + len(marker)
    end = text.index(closing, start)
    return text[start:end]


def parse_string_array(raw: str) -> list[str]:
    values = json.loads(f"[{raw}]")
    return [html.unescape(str(value)).strip() for value in values if str(value).strip()]


def parse_notes(text: str) -> dict[str, str]:
    try:
        block = block_between(text, "const NOTES = {")
    except ValueError:
        return {}

    notes: dict[str, str] = {}
    for match in re.finditer(r"(?m)^\s*(\w+):\s*`([\s\S]*?)`\s*,?\s*$", block):
        key, raw = match.group(1), match.group(2)
        raw = re.sub(r"<br\s*/?>", "\n", raw, flags=re.I)
        raw = re.sub(r"</p\s*>", "\n\n", raw, flags=re.I)
        raw = re.sub(r"<[^>]+>", "", raw)
        raw = html.unescape(raw)
        raw = re.sub(r"[ \t]+\n", "\n", raw)
        raw = re.sub(r"\n{3,}", "\n\n", raw).strip()
        notes[key] = raw
    return notes


def parse_movements(text: str) -> list[dict]:
    block = block_between(text, "const DETAIL = {")
    notes = parse_notes(text)
    movements: list[dict] = []

    for match in re.finditer(r"(?m)^\s{2}(\w+):\{(.*?)\},?\s*$", block, re.S):
        movement_id, body = match.group(1), match.group(2)
        title_match = FIELD_RE["title"].search(body)
        if not title_match:
            continue

        title = html.unescape(title_match.group(1)).strip()
        year_match = YEAR_RE.search(title)
        start_year = int(year_match.group(1)) if year_match else None
        end_year = None
        ongoing = False
        if year_match:
            if year_match.group(2):
                end_year = int(year_match.group(2))
            else:
                ongoing = True

        name = YEAR_RE.sub("", title)
        name = re.sub(r"\s*[（(]\s*[）)]?\s*$", "", name).strip()

        def array_field(field: str) -> list[str]:
            found = FIELD_RE[field].search(body)
            return parse_string_array(found.group(1)) if found else []

        chapter_match = FIELD_RE["chapter"].search(body)
        region_match = FIELD_RE["region"].search(body)
        people = array_field("people")
        works = array_field("works")
        evaluation = array_field("evaluation")

        # Obvious nationality correction from the hand-written source page.
        people = [
            "C.F.A. Voysey（英）" if "C.F.A. Voysey" in person else person
            for person in people
        ]

        movement = {
            "id": movement_id,
            "name": name,
            "fullTitle": title,
            "startYear": start_year,
            "endYear": end_year,
            "ongoing": ongoing,
            "yearLabel": year_match.group(0).replace("+", "+") if year_match else "",
            "region": html.unescape(region_match.group(1)) if region_match else "",
            "chapter": chapter_match.group(1) if chapter_match else "",
            "phaseId": PHASES.get(movement_id),
            "people": people,
            "works": works,
            "evaluation": evaluation,
        }
        if notes.get(movement_id):
            movement["note"] = notes[movement_id]
        if movement_id == "decon":
            movement["editorNote"] = "旧稿作品名“Vitol Tower”可能为 Vitra 相关建筑，需回原始资料核对。"
        movements.append(movement)

    if len(movements) < 30:
        raise RuntimeError(f"only parsed {len(movements)} timeline movements")
    return movements


def main() -> int:
    if not SOURCE.exists():
        raise SystemExit(f"missing legacy source: {SOURCE}")

    text = SOURCE.read_text(encoding="utf-8")
    movements = parse_movements(text)
    payload = {
        "version": 1,
        "title": "世界现代设计史运动时间线",
        "summary": "由桌面旧版交互式时间线结构化导入；按章节、地区和流派详情浏览，不再依赖旧 HTML 的绝对定位。",
        "domain": {"startYear": 1820, "endYear": 2025},
        "chapters": CHAPTERS,
        "phases": PHASE_META,
        "movements": movements,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"parsed {len(movements)} movements -> {OUTPUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
