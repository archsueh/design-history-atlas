#!/usr/bin/env python3
"""Infer lost fill-in blanks from scanned OCR fragment coordinates.

The scanned China craft bank often loses underline characters while OCR keeps
separate text fragments apart on the same line.  A wide horizontal gap between
two fragments is therefore evidence of a blank.  We map that gap back to the
parsed question using short normalized text anchors.  Unmapped or ambiguous
gaps are skipped; raw JSONL and OCR JSON are never modified.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from fill_block_repair import _ocr_source_prefix

ROOT = Path(__file__).resolve().parents[1]
OCR_PAGE_DIR = ROOT / "private-data" / "ocr"
PLACEHOLDER = "______"
OCR_CACHE: dict[tuple[str, int], list[list[dict[str, Any]]]] = {}
TEXT_CHAR_RE = re.compile(r"[\u4e00-\u9fffA-Za-z0-9]")
QUESTION_NUMBER_RE = re.compile(r"^\s*0*(\d{1,3})\s*[，,．.、]?")
ANSWER_LINE_RE = re.compile(r"答\s*案\s*】?")
NEXT_QUESTION_RE = re.compile(r"^\s*\d{1,3}\s*[，,．.、]")
SECTION_LINE_RE = re.compile(r"^\s*[一二三四五六七八九十]+\s*[、.．]")


def _normalize_with_map(text: str) -> tuple[str, list[int]]:
    chars: list[str] = []
    indices: list[int] = []
    for index, char in enumerate(text):
        if TEXT_CHAR_RE.fullmatch(char):
            chars.append(char)
            indices.append(index)
    return "".join(chars), indices


def _normalize(text: str) -> str:
    return _normalize_with_map(text)[0]


def _page_lines(prefix: str, page: int) -> list[list[dict[str, Any]]]:
    cache_key = (prefix, page)
    if cache_key in OCR_CACHE:
        return OCR_CACHE[cache_key]

    matches = list(OCR_PAGE_DIR.glob(f"{prefix}-*/pages/p{page:04d}.json"))
    if not matches:
        OCR_CACHE[cache_key] = []
        return []

    data = json.loads(matches[0].read_text(encoding="utf-8"))
    items: list[dict[str, Any]] = []
    for raw in data.get("ocr_result", []):
        height = raw["bottom_right_y"] - raw["top_left_y"]
        items.append({
            "text": raw.get("content", ""),
            "x0": raw["top_left_x"],
            "x1": raw["bottom_right_x"],
            "yc": (raw["top_left_y"] + raw["bottom_right_y"]) / 2,
            "height": height,
        })

    clusters: list[dict[str, Any]] = []
    for item in sorted(items, key=lambda x: (x["yc"], x["x0"])):
        for cluster in clusters:
            if abs(item["yc"] - cluster["yc"]) < max(18, 0.55 * max(item["height"], cluster["height"])):
                cluster["items"].append(item)
                cluster["yc"] = sum(x["yc"] for x in cluster["items"]) / len(cluster["items"])
                cluster["height"] = max(cluster["height"], item["height"])
                break
        else:
            clusters.append({"yc": item["yc"], "height": item["height"], "items": [item]})

    lines = [
        sorted(cluster["items"], key=lambda x: x["x0"])
        for cluster in sorted(clusters, key=lambda x: x["yc"])
    ]
    OCR_CACHE[cache_key] = lines
    return lines


def _line_text(items: list[dict[str, Any]]) -> str:
    return "".join(item["text"] for item in items)


def _find_stem_lines(
    prefix: str,
    start_page: int,
    number: int | None,
    question_norm: str,
) -> list[list[dict[str, Any]]]:
    anchor = question_norm[:8]
    if not anchor:
        return []

    for page in range(start_page, start_page + 3):
        lines = _page_lines(prefix, page)
        for line_index, items in enumerate(lines):
            line_text = _line_text(items)
            line_norm = _normalize(line_text)
            number_ok = True
            if number is not None:
                number_ok = bool(re.match(rf"^0*{number}(?=\D|\d)", line_norm))

            if anchor in line_norm:
                if number is not None and not number_ok:
                    continue
            elif number_ok:
                # A wrapped first OCR line may contain only the number/first chars.
                combined = line_norm
                for extra in lines[line_index + 1:line_index + 3]:
                    combined += _normalize(_line_text(extra))
                if anchor not in combined[:120]:
                    continue
            else:
                continue

            stem_lines: list[list[dict[str, Any]]] = []
            for candidate in lines[line_index:]:
                text = _line_text(candidate)
                if ANSWER_LINE_RE.search(text):
                    break
                if stem_lines and (NEXT_QUESTION_RE.match(text) or SECTION_LINE_RE.match(text)):
                    break
                stem_lines.append(candidate)
                if len(stem_lines) >= 8:
                    break
            if stem_lines:
                return stem_lines
    return []


def _anchor_boundary(
    question_norm: str,
    norm_map: list[int],
    left_norm: str,
    right_norm: str,
) -> int | None:
    # Leading blank after the question number: parser has stripped the number.
    left_without_number = re.sub(r"^\d{1,3}", "", left_norm)
    if right_norm and (not left_without_number or len(left_without_number) <= 1):
        right_head = right_norm[:min(6, len(right_norm))]
        for length in range(len(right_head), 1, -1):
            positions = [
                match.start()
                for match in re.finditer(re.escape(right_head[:length]), question_norm)
            ]
            if len(positions) == 1:
                return norm_map[positions[0]]
        if not left_without_number:
            return 0
        return None

    if not right_norm or not left_without_number:
        return None

    left_tail = left_without_number[-min(6, len(left_without_number)):]
    right_head = right_norm[:min(6, len(right_norm))]

    for right_length in range(len(right_head), 1, -1):
        fragment = right_head[:right_length]
        for match in re.finditer(re.escape(fragment), question_norm):
            position = match.start()
            for left_length in range(min(5, len(left_tail)), 1, -1):
                expected_left = left_tail[-left_length:]
                if position >= left_length and question_norm[position - left_length:position] == expected_left:
                    return norm_map[position]
    return None


def repair_ocr_blank_positions(q: dict[str, Any]) -> dict[str, Any]:
    if q.get("type") != "fill":
        return q
    codes = q.get("fillRepairCodes") or []
    if "blank-position-unknown" not in codes or "ocr-geometry-slots" in codes:
        return q

    prefix = _ocr_source_prefix(q)
    page = q.get("pageStart") or q.get("sourcePage")
    if not prefix or not isinstance(page, int):
        return q

    question = str(q.get("question") or "")
    question_norm, norm_map = _normalize_with_map(question)
    if not question_norm:
        return q

    stem_lines = _find_stem_lines(prefix, page, q.get("number"), question_norm)
    if not stem_lines:
        return q

    insertion_indices: set[int] = set()

    for items in stem_lines:
        for gap_index in range(len(items) - 1):
            left_item = items[gap_index]
            right_item = items[gap_index + 1]
            gap = right_item["x0"] - left_item["x1"]
            char_height = max(left_item["height"], right_item["height"])
            if gap < 55 or gap < 2.1 * char_height:
                continue

            left_norm = _normalize(_line_text(items[:gap_index + 1]))
            right_norm = _normalize(_line_text(items[gap_index + 1:]))
            boundary = _anchor_boundary(question_norm, norm_map, left_norm, right_norm)
            if boundary is None:
                continue
            if boundary > 0 and question[max(0, boundary - 3):boundary].endswith("___"):
                continue
            insertion_indices.add(boundary)

    if not insertion_indices:
        return q

    repaired_question = question
    for index in sorted(insertion_indices, reverse=True):
        repaired_question = (
            repaired_question[:index] + PLACEHOLDER + repaired_question[index:]
        )

    repaired = dict(q)
    repaired["question"] = repaired_question
    repaired["fillBlankLoss"] = True
    repaired["fillRepairCodes"] = [
        code for code in codes if code != "blank-position-unknown"
    ] + ["ocr-geometry-slots"]
    return repaired
