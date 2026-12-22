#!/usr/bin/env python3
"""Conservative display-layer repairs for OCR fill-in-the-blank stems.

Scanned answer books often lose blank lines.  The parser then concatenates
fragments such as "还有" + "和" into "还有和".  We do not rewrite the raw JSONL;
this module only adds visible placeholders and review flags during the private
build.  Position inference is deliberately limited to high-confidence syntax.
"""

from __future__ import annotations

import re
from typing import Any

BLANK_RE = re.compile(r"_{2,}|＿{2,}|（\s*）|\(\s*\)|□+")
EMPTY_QUOTE_RE = re.compile(r"(“)\s*(”)")
CONJUNCTIONS = "和与及"
CONJUNCTION_GAP_RE = re.compile(
    rf"(还有|主要有|其中主要有|包括|可分为|分为|有|是|为)([{CONJUNCTIONS}])"
)
TERMINAL_CONJUNCTION_RE = re.compile(rf"[{CONJUNCTIONS}]$")
TERMINAL_CUE_RE = re.compile(
    r"(?:还有|主要有|其中主要有|包括|可分为|分为|有|是|为|称为|称作|叫做|叫作|"
    r"形成|写成|誉为|称为“[^”]{0,12}”)$"
)
PLACEHOLDER = "______"
ANSWER_COLON_RE = re.compile(r"[：:]")
ANSWER_SENTENCE_RE = re.compile(r"[。！？!?]")
BRACKET_PAIRS = {"《": "》", "（": "）", "(": ")", "“": "”", "‘": "’"}
CLOSING_BRACKETS = set(BRACKET_PAIRS.values())


def has_blank_marker(question: str) -> bool:
    return bool(BLANK_RE.search(question or ""))


def split_top_level_answer_colons(text: str) -> list[str]:
    """Split on colons outside titles/parentheses/quoted spans."""
    parts: list[str] = []
    depth: list[str] = []
    start = 0

    for i, char in enumerate(text):
        if char in BRACKET_PAIRS:
            depth.append(BRACKET_PAIRS[char])
        elif char in CLOSING_BRACKETS and depth and depth[-1] == char:
            depth.pop()
        elif char in ":：" and not depth:
            parts.append(text[start:i])
            start = i + 1

    parts.append(text[start:])
    return parts


def repair_fill_answer_separators(q: dict[str, Any]) -> dict[str, Any]:
    """Normalize OCR colons used as separators in short fill answer keys.

    The scanned China craft bank frequently recognizes the answer-key
    semicolon as a colon.  Only short, sentence-free multi-item answers are
    transformed; explanatory colons and colons inside titles are preserved.
    """
    if q.get("type") != "fill":
        return q

    answer = q.get("answerText")
    if not isinstance(answer, str):
        return q

    text = answer.strip()
    if (
        not text
        or len(text) > 80
        or ANSWER_SENTENCE_RE.search(text)
        or not ANSWER_COLON_RE.search(text)
    ):
        return q

    parts = split_top_level_answer_colons(text)
    if len(parts) < 2:
        return q

    normalized_parts = [part.strip() for part in parts]
    if any(
        not part
        or len(part) > 30
        or not re.search(r"[\u4e00-\u9fff]", part)
        for part in normalized_parts
    ):
        return q

    repaired_text = "；".join(normalized_parts)
    if repaired_text == text:
        return q

    repaired = dict(q)
    repaired["answerText"] = repaired_text
    codes = list(q.get("answerRepairCodes") or [])
    code = "colon-separator-to-semicolon"
    if code not in codes:
        codes.append(code)
    repaired["answerRepairCodes"] = codes
    return repaired


def repair_fill_question(q: dict[str, Any]) -> dict[str, Any]:
    """Return a copy with inferred blank markers for malformed fill stems."""
    if q.get("type") != "fill":
        return q

    stem = str(q.get("question", "")).strip()
    if not stem or has_blank_marker(stem):
        return q

    codes: list[str] = []

    if EMPTY_QUOTE_RE.search(stem):
        stem = EMPTY_QUOTE_RE.sub(rf"\1{PLACEHOLDER}\2", stem, count=1)
        codes.append("quoted-slot")
    elif CONJUNCTION_GAP_RE.search(stem):
        stem = CONJUNCTION_GAP_RE.sub(
            lambda m: f"{m.group(1)}{PLACEHOLDER}{m.group(2)}{PLACEHOLDER}",
            stem,
            count=1,
        )
        codes.append("conjunction-slots")
    elif TERMINAL_CONJUNCTION_RE.search(stem):
        stem = f"{stem}{PLACEHOLDER}"
        codes.append("terminal-conjunction-slot")
    elif TERMINAL_CUE_RE.search(stem):
        stem = f"{stem}{PLACEHOLDER}"
        codes.append("terminal-slot")
    else:
        codes.append("blank-position-unknown")

    repaired = dict(q)
    repaired["question"] = stem
    repaired["fillBlankLoss"] = True
    repaired["fillRepairCodes"] = codes
    return repaired
