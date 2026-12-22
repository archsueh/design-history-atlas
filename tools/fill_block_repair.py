#!/usr/bin/env python3
"""Rebuild merged fill-in-the-blank blocks from extracted PDF text.

The parser can lose question boundaries when a number is glued to a year
("219世纪") or when a prompt starts with a full-width parenthesis.  A single
record may then contain the answers/explanations of many later questions.
This build-time repair re-parses the sequential source block; raw JSONL is not
modified.
"""

from __future__ import annotations

import copy
import re
from typing import Any

from source_block_repair import (
    SECTION_RE,
    _load_pages,
    _normalize_inline,
    _page_at,
    _page_window,
    _question_start_pattern,
)

EMBEDDED_QUESTION_RE = re.compile(
    r"(?:^|\n)\s*\d{1,3}[^\n]{0,240}(?:_{2,}|＿{2,}|（\s*）|\(\s*\))",
    re.S,
)
ANSWER_MARK_RE = re.compile(r"【答案】\s*")
EXPLANATION_MARK_RE = re.compile(r"【解析】\s*")
MAX_FILL_QUESTIONS = 40
PAGE_SPAN = 25


def has_embedded_fill_block(q: dict[str, Any]) -> bool:
    if q.get("type") != "fill":
        return False
    blob = f"{q.get('answerText', '')}\n{q.get('explanation', '')}"
    return bool(EMBEDDED_QUESTION_RE.search(blob))


def _strip_question_number(stem: str, number: int) -> str:
    # Keep the trailing "19" in OCR-glued numbering such as "219世纪".
    cleaned = re.sub(rf"^\s*0*{number}(?=\D|\d{{2}}\s*世纪|\d{{4}}\s*(?:年|世纪))", "", stem, count=1)
    return cleaned.strip()


def _parse_fill_block(block: str, number: int) -> dict[str, str] | None:
    answer_match = ANSWER_MARK_RE.search(block)
    if not answer_match:
        return None

    stem = _normalize_inline(block[:answer_match.start()])
    stem = _strip_question_number(stem, number)
    # Some source lines lose the blank itself (e.g. "提出了的立场").  Keep the
    # block and let fill_repair mark the missing position instead of failing the
    # whole sequential split.
    if len(stem) < 4:
        return None

    answer_part = block[answer_match.end():]
    explanation_match = EXPLANATION_MARK_RE.search(answer_part)
    if explanation_match:
        answer = _normalize_inline(answer_part[:explanation_match.start()])
        explanation = _normalize_inline(answer_part[explanation_match.end():])
    else:
        answer = _normalize_inline(answer_part)
        explanation = ""

    # The final block may run into the next exam section.
    explanation = SECTION_RE.split(explanation, maxsplit=1)[0].strip()
    answer = SECTION_RE.split(answer, maxsplit=1)[0].strip()

    if len(answer) < 1:
        return None

    return {
        "question": stem,
        "answerText": answer,
        "explanation": explanation,
    }


def repair_merged_fill_record(q: dict[str, Any]) -> list[dict[str, Any]]:
    if q.get("type") != "fill" or not has_embedded_fill_block(q):
        return [q]

    start_number = q.get("number")
    source = q.get("source") or {}
    doc_id = source.get("docId") or q.get("sourceDocId")
    start_page = q.get("pageStart") or q.get("sourcePage")

    if not (isinstance(start_number, int) and doc_id and start_page):
        return [q]

    pages = _load_pages(str(doc_id))
    if not pages:
        return [q]

    text, spans = _page_window(pages, int(start_page), span=PAGE_SPAN)
    if not text:
        return [q]

    first_pattern = _question_start_pattern(start_number)
    first_match = first_pattern.search(text)
    if not first_match:
        return [q]

    boundaries: list[tuple[int, int]] = []
    search_pos = first_match.start()
    expected = start_number

    while expected < start_number + MAX_FILL_QUESTIONS:
        pattern = _question_start_pattern(expected)
        match = pattern.search(text, search_pos)
        if not match:
            break
        boundaries.append((expected, match.start()))
        search_pos = match.end()
        expected += 1

        # A following non-fill section ends the fill list.
        next_section = SECTION_RE.search(text, match.end())
        next_question_pattern = _question_start_pattern(expected)
        next_question = next_question_pattern.search(text, match.end())
        if next_section and (not next_question or next_section.start() < next_question.start()):
            break

    if len(boundaries) < 2:
        return [q]

    children: list[dict[str, Any]] = []
    parent_id = q.get("id", "fill")

    for index, (number, start) in enumerate(boundaries):
        if index + 1 < len(boundaries):
            end = boundaries[index + 1][1]
        else:
            section_match = SECTION_RE.search(text, start + 1)
            end = section_match.start() if section_match else min(len(text), start + 6000)

        block = text[start:end]
        parsed = _parse_fill_block(block, number)
        if parsed is None:
            # Do not replace a source record with a partial/incorrect split.
            return [q]

        page = _page_at(start, spans, int(start_page))
        child = copy.deepcopy(q)
        child.update({
            "id": f"{parent_id}-fill-rebuilt-p{page}-q{number}",
            "number": number,
            "pageStart": page,
            "question": parsed["question"],
            "answerText": parsed["answerText"],
            "explanation": parsed["explanation"],
            "reviewStatus": "source_rebuilt",
            "sourceRebuild": {
                "from": "extracted-pdf-fill-block",
                "docId": doc_id,
                "parentId": parent_id,
                "page": page,
            },
        })
        children.append(child)

    return children


def expand_structural_fill_records(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    expanded: list[dict[str, Any]] = []
    for record in records:
        expanded.extend(repair_merged_fill_record(record))
    return expanded
