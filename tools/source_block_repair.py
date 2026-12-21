#!/usr/bin/env python3
"""Rebuild a few choice-question blocks from clean extracted PDF text.

The original JSONL parser occasionally merged an answer key and every following
choice explanation into one record.  We do not rewrite the raw JSONL.  This
optional build-time repair uses the local text extraction when it can parse a
complete sequential block; otherwise it leaves the source record untouched so
the UI can still mark it as needing a structural split.
"""

from __future__ import annotations

import copy
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXTRACTED_DIR = ROOT / "private-data" / "extracted"

OPTION_RE = re.compile(r"(?<![A-Za-z])([A-D])\s*[．.、]\s*")
ANSWER_MARK_RE = re.compile(r"【答案】\s*([A-D])\s*[．.。、]?")
SECTION_RE = re.compile(r"(?m)^\s*[一二三四五六七八九十]+\s*[、.．]")
PAGE_MARK_RE = re.compile(r"=====\s*PAGE\s+(\d+)\s*=====")
ANSWER_BLOB_RE = re.compile(r"^[\sA-D．.、]+")

_text_cache: dict[str, str] = {}


def _normalize_inline(text: str) -> str:
    lines = [line.strip() for line in text.splitlines()]
    lines = [line for line in lines if line and not PAGE_MARK_RE.search(line)]
    text = "".join(lines)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _question_start_pattern(number: int) -> re.Pattern[str]:
    # OCR can concatenate the question number with a year, e.g. "1020世纪".
    return re.compile(
        rf"(?m)^\s*0*{number}(?=\D|\d{{4}}\s*(?:年|世纪)|\d{{2}}\s*世纪)"
    )


def _load_pages(doc_id: str) -> dict[int, str]:
    if doc_id in _text_cache:
        raw = _text_cache[doc_id]
    else:
        matches = sorted(EXTRACTED_DIR.glob(f"{doc_id}-*.txt"))
        if not matches:
            return {}
        raw = matches[0].read_text(encoding="utf-8")
        _text_cache[doc_id] = raw

    pages: dict[int, list[str]] = {}
    current: int | None = None
    for line in raw.splitlines():
        marker = PAGE_MARK_RE.search(line)
        if marker:
            current = int(marker.group(1))
            pages.setdefault(current, [])
        elif current is not None:
            pages[current].append(line)
    return {page: "\n".join(lines) for page, lines in pages.items()}


def _page_window(pages: dict[int, str], start_page: int, span: int = 12) -> tuple[str, list[tuple[int, int]]]:
    chunks: list[str] = []
    spans: list[tuple[int, int]] = []
    cursor = 0
    for page in range(start_page, start_page + span + 1):
        text = pages.get(page)
        if text is None:
            continue
        if chunks:
            cursor += 1
        start = cursor
        chunks.append(text)
        cursor += len(text)
        spans.append((start, cursor, page))
    return "\n".join(chunks), spans


def _page_at(position: int, spans: list[tuple[int, int]], default: int) -> int:
    for start, end, page in spans:
        if start <= position < end:
            return page
    return default


def _parse_choice_block(block: str, number: int, page: int) -> dict | None:
    option_matches = list(OPTION_RE.finditer(block))
    if len(option_matches) < 4:
        return None
    letters = [m.group(1) for m in option_matches[:4]]
    if letters != ["A", "B", "C", "D"]:
        return None

    first_option = option_matches[0]
    stem = _normalize_inline(block[:first_option.start()])
    stem = re.sub(rf"^0*{number}\s*", "", stem).strip()
    if len(stem) < 4:
        return None

    options = []
    for index, marker in enumerate(option_matches[:4]):
        end = option_matches[index + 1].start() if index + 1 < 4 else len(block)
        option_text = _normalize_inline(block[marker.end():end])
        # The fourth option runs into the answer marker in extracted text.
        option_text = re.split(r"【答案】", option_text, maxsplit=1)[0].strip()
        if not option_text:
            return None
        options.append({"key": marker.group(1), "text": option_text})

    answer_match = ANSWER_MARK_RE.search(block)
    if not answer_match:
        return None
    answer = answer_match.group(1)

    explanation = ""
    explanation_match = re.search(r"【解析】", block)
    if explanation_match:
        explanation = block[explanation_match.end():]
    else:
        explanation = block[answer_match.end():]
    explanation = _normalize_inline(explanation)
    explanation = SECTION_RE.split(explanation, maxsplit=1)[0].strip()
    if len(explanation) < 4:
        return None

    return {
        "number": number,
        "pageStart": page,
        "question": stem,
        "options": options,
        "answerText": answer,
        "explanation": explanation,
    }


def _answer_blob_count(answer_text: str) -> int:
    if not isinstance(answer_text, str):
        return 0
    match = ANSWER_BLOB_RE.match(answer_text)
    if not match:
        return 0
    return len(re.findall(r"[A-D]", match.group(0)))


def repair_structural_choice_record(q: dict) -> list[dict]:
    """Return parsed child records when this record is a merged answer block."""
    if q.get("type") != "choice":
        return [q]

    count = _answer_blob_count(q.get("answerText", ""))
    start_number = q.get("number")
    source = q.get("source") or {}
    doc_id = source.get("docId") or q.get("sourceDocId")
    start_page = q.get("pageStart") or q.get("sourcePage")

    if not (8 <= count <= 30 and isinstance(start_number, int) and doc_id and start_page):
        return [q]

    pages = _load_pages(str(doc_id))
    if not pages:
        return [q]

    text, spans = _page_window(pages, int(start_page))
    if not text:
        return [q]

    first_pattern = _question_start_pattern(start_number)
    first_match = first_pattern.search(text)
    if not first_match:
        return [q]

    boundaries: list[tuple[int, int]] = []
    search_pos = first_match.start()
    for offset in range(count):
        number = start_number + offset
        pattern = _question_start_pattern(number)
        match = pattern.search(text, search_pos)
        if not match:
            return [q]
        boundaries.append((number, match.start()))
        search_pos = match.end()

    section_match = SECTION_RE.search(text, boundaries[-1][1] + 1)
    final_end = section_match.start() if section_match else min(len(text), boundaries[-1][1] + 5000)

    children: list[dict] = []
    parent_id = q.get("id", "choice")
    for index, (number, start) in enumerate(boundaries):
        end = boundaries[index + 1][1] if index + 1 < len(boundaries) else final_end
        block = text[start:end]
        page = _page_at(start, spans, int(start_page))
        parsed = _parse_choice_block(block, number, page)
        if parsed is None:
            return [q]

        child = copy.deepcopy(q)
        child.update({
            "id": f"{parent_id}-rebuilt-p{page}-q{number}",
            "number": number,
            "pageStart": page,
            "question": parsed["question"],
            "options": parsed["options"],
            "answerText": parsed["answerText"],
            "explanation": parsed["explanation"],
            "answerKeyBlob": "",
            "reviewStatus": "source_rebuilt",
            "sourceRebuild": {
                "from": "extracted-pdf-text",
                "docId": doc_id,
                "parentId": parent_id,
                "page": page,
            },
        })
        children.append(child)

    return children


def expand_structural_choice_records(records: list[dict]) -> list[dict]:
    expanded: list[dict] = []
    for record in records:
        expanded.extend(repair_structural_choice_record(record))
    return expanded
